"""Offline contract and gate tests. No scanners, credentials, or network needed."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / ".github/workflows"

def workflow(name):
    return yaml.load((WORKFLOWS / (name + ".yml")).read_text(), Loader=yaml.BaseLoader)

def script(name, job, step_name):
    return next(s["run"] for s in workflow(name)["jobs"][job]["steps"] if s.get("name") == step_name)

def run_shell(source, **env):
    with tempfile.TemporaryDirectory() as temp:
        output = Path(temp) / "summary.txt"
        return subprocess.run(["bash", "-e", "-c", source], env={**os.environ, "GITHUB_STEP_SUMMARY": str(output), **env},
                              capture_output=True, text=True, timeout=10)

class WorkflowContract(unittest.TestCase):
    def test_yaml_triggers_no_privileged_pr(self):
        for path in WORKFLOWS.glob("*.yml"):
            with self.subTest(path=path.name):
                config = workflow(path.stem)
                self.assertIn("jobs", config)
                self.assertNotIn("pull_request_target", config["on"])
                self.assertIn("permissions", config)
                if path.stem != "self-test":
                    self.assertIn("workflow_call", config["on"])

    def test_action_pins_and_local_calls(self):
        for path in WORKFLOWS.glob("*.yml"):
            for ref in re.findall(r"(?m)^\s*(?:-\s*)?uses:\s*([^\s#]+)", path.read_text()):
                with self.subTest(path=path.name, uses=ref):
                    if ref.startswith("./"):
                        self.assertTrue((ROOT / ref[2:]).is_file(), ref)
                    else:
                        self.assertRegex(ref, r"@[a-f0-9]{40}$")

    def test_no_interpolation_in_shell(self):
        for path in WORKFLOWS.glob("*.yml"):
            for job in workflow(path.stem)["jobs"].values():
                for step in job.get("steps", []):
                    if "run" in step:
                        self.assertNotIn("${{", step["run"], path.name)
                        result = subprocess.run(["bash", "-n"], input=step["run"], text=True, capture_output=True)
                        self.assertEqual(result.returncode, 0, f"{path.name}: {result.stderr}")

    def test_checkout_never_persists_credentials(self):
        for path in WORKFLOWS.glob("*.yml"):
            for job in workflow(path.stem)["jobs"].values():
                for step in job.get("steps", []):
                    if step.get("uses", "").startswith("actions/checkout@"):
                        self.assertEqual(step["with"]["persist-credentials"], "false")

    def test_legacy_trivy_alias_preserves_inputs(self):
        old, alias = workflow("trivy-dependencies"), workflow("trivy")
        self.assertEqual(old["on"]["workflow_call"]["inputs"], alias["on"]["workflow_call"]["inputs"])
        self.assertEqual(set(alias["jobs"]["scan"]["with"]), set(alias["on"]["workflow_call"]["inputs"]))
        self.assertEqual(alias["on"]["workflow_call"]["inputs"]["exit-code"]["default"], "1")

    def test_trivy_artifacts_distinguish_scan_type(self):
        report_steps = workflow("trivy-dependencies")["jobs"]["trivy"]["steps"]
        artifact = next(s for s in report_steps if s.get("uses", "").startswith("actions/upload-artifact@"))
        sarif = next(s for s in report_steps if s.get("uses", "").startswith("github/codeql-action/upload-sarif@"))
        self.assertIn("inputs.scan-type", artifact["with"]["name"])
        self.assertIn("inputs.scan-type", sarif["with"]["category"])

    def test_scan_artifact_requires_validated_evidence(self):
        for path in WORKFLOWS.glob("*.yml"):
            for job in workflow(path.stem)["jobs"].values():
                for step in job.get("steps", []):
                    if step.get("uses", "").startswith("actions/upload-artifact@"):
                        self.assertIn("outputs.ready == 'true'", step["if"])
                        self.assertIn("runner.temp", step["with"]["path"])
                        self.assertEqual(step["with"]["if-no-files-found"], "error")

    def test_no_write_permissions_for_untrusted_source_scans(self):
        for name in ["gitleaks", "semgrep", "trivy", "trivy-dependencies", "security", "dockerfile", "workflow-audit", "kubernetes"]:
            self.assertNotIn("id-token", workflow(name)["permissions"])
            self.assertNotEqual(workflow(name)["permissions"].get("contents"), "write")
            self.assertNotEqual(workflow(name)["permissions"].get("packages"), "write")

class GateTests(unittest.TestCase):
    def setUp(self):
        self.gate = script("security", "security-gate", "Evaluate required checks")
        self.ok = dict(SECRETS="success", SAST="success", DEPENDENCIES="success", WORKFLOWS="success",
                       CONFIGURATION="success", DOCKERFILE="success", CONFIG_ENABLED="true", DOCKERFILE_PATH="Dockerfile")

    def test_clean(self):
        self.assertEqual(run_shell(self.gate, **self.ok).returncode, 0)

    def test_every_required_failure_blocks(self):
        for job in ["SECRETS", "SAST", "DEPENDENCIES", "WORKFLOWS", "CONFIGURATION", "DOCKERFILE"]:
            for status in ["failure", "cancelled", "skipped"]:
                with self.subTest(job=job, status=status):
                    self.assertNotEqual(run_shell(self.gate, **{**self.ok, job: status}).returncode, 0)

    def test_optional_skip_is_explicit(self):
        env = {**self.ok, "CONFIG_ENABLED": "false", "CONFIGURATION": "skipped", "DOCKERFILE_PATH": "", "DOCKERFILE": "skipped"}
        self.assertEqual(run_shell(self.gate, **env).returncode, 0)
        self.assertNotEqual(run_shell(self.gate, **{**env, "DOCKERFILE": "failure"}).returncode, 0)

    def test_signing_guard(self):
        guard = script("sign-image", "signature", "Validate image and release context")
        env = dict(IMAGE="ghcr.io/ci-cd-guru-s/notes@" + "sha256:" + "a"*64,
                   IDENTITY="https://github.com/ci-cd-guru-s/notes/.github/workflows/ci.yml@refs/heads/main",
                   EVENT="push", REF="refs/heads/main", DEFAULT_BRANCH="main", PROTECTED="true", OWNER="ci-cd-guru-s")
        self.assertEqual(run_shell(guard, **env).returncode, 0)
        for key, value in [("IMAGE","ghcr.io/ci-cd-guru-s/notes:latest"), ("EVENT","pull_request"), ("REF","refs/heads/feature"), ("PROTECTED","false"), ("OWNER","other"), ("IDENTITY","*")]:
            with self.subTest(key=key):
                self.assertNotEqual(run_shell(guard, **{**env,key:value}).returncode, 0)

    def test_dast_guard(self):
        guard = script("dast", "baseline", "Require manual protected-branch run and approved HTTPS staging URL")
        env = {"TARGET":"https://staging.example.org/", "EVENT":"workflow_dispatch","PROTECTED":"true"}
        self.assertEqual(run_shell(guard, **env).returncode, 0)
        for key, value in [("EVENT","pull_request"), ("PROTECTED","false"), ("TARGET","http://staging.example.org/"), ("TARGET","https://bad;example.org/")]:
            self.assertNotEqual(run_shell(guard, **{**env,key:value}).returncode, 0)

class KubernetesPolicyTests(unittest.TestCase):
    def check_policy(self, spec):
        shell = script("kubernetes", "manifests", "Enforce workload policy")
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)
            (p/"manifests.yaml").write_text(yaml.safe_dump(spec))
            result = subprocess.run(["bash", "-e", "-c", shell], env={**os.environ, "RUNNER_TEMP":temp, "GITHUB_OUTPUT":str(p/"out")},
                                    capture_output=True, text=True, timeout=10)
            return result, json.loads((p/"workload-policy.json").read_text())
    def setUp(self):
        self.spec = {"apiVersion":"apps/v1","kind":"Deployment","metadata":{"name":"notes"},
                     "spec":{"template":{"spec":{"containers":[{"name":"app","image":"ghcr.io/org/notes@sha256:"+"f"*64,
                       "resources":{"limits":{"memory":"256Mi"}},"securityContext":{"runAsNonRoot":True,"allowPrivilegeEscalation":False}}]}}}}
    def test_clean_workload(self):
        rc, report = self.check_policy(self.spec)
        self.assertEqual(rc.returncode, 0, rc.stderr)
        self.assertEqual(report["errors"], [])

    def test_tag_and_privilege_block(self):
        c = self.spec["spec"]["template"]["spec"]["containers"][0]
        c["image"] = "nginx:latest"
        c["securityContext"]["privileged"] = True
        rc, report = self.check_policy(self.spec)
        self.assertNotEqual(rc.returncode, 0)
        self.assertEqual(len(report["errors"]), 2)

    def test_rollout_and_host_path(self):
        self.spec["kind"] = "Rollout"
        self.spec["spec"]["template"]["spec"]["volumes"] = [{"name":"host","hostPath":{"path":"/"}}]
        rc, report = self.check_policy(self.spec)
        self.assertNotEqual(rc.returncode, 0)
        self.assertIn("hostPath", report["errors"][0])


class ScannerResultTests(unittest.TestCase):
    def test_trivy_result_modes_and_error(self):
        source = script("trivy-dependencies", "trivy", "Run scanner and enforce policy")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            work = root / "workspace"
            work.mkdir()
            # A fake binary emulates result files/return codes; no real scan or network.
            stub = bin_dir / "trivy"
            stub.write_text("""#!/bin/bash
set -eu
if [[ "$1" == convert ]]; then
  printf '%s' '{"version":"2.1.0","runs":[]}' > trivy-results.sarif
  exit 0
fi
if [[ "$MOCK_STATUS" == 2 ]]; then exit 2; fi
if [[ "$MOCK_STATUS" == 3 ]]; then echo invalid > trivy.json; exit 0; fi
printf '%s' '{"SchemaVersion":2,"ArtifactName":"fixture","Results":[]}' > trivy.json
exit "$MOCK_STATUS"
""")
            stub.chmod(0o755)
            for mode, status, expected in [("0","0",0), ("1","0",0), ("0","42",0), ("1","42",1),
                                            ("0","2",2), ("1","2",2), ("0","3",1), ("9","0",1)]:
                with self.subTest(mode=mode, status=status):
                    out = root / "output"
                    out.write_text("")
                    env = {**os.environ, "PATH":f"{bin_dir}:{os.environ['PATH']}", "GITHUB_WORKSPACE":str(work),
                           "RUNNER_TEMP":temp, "GITHUB_OUTPUT":str(out), "SCAN_TYPE":"fs", "SCAN_REF":".",
                           "SEVERITY":"HIGH,CRITICAL", "EXIT_MODE":mode, "MOCK_STATUS":status}
                    result = subprocess.run(["bash","-e","-c",source], env=env, capture_output=True, text=True, timeout=10)
                    self.assertEqual(result.returncode, expected, result.stderr)
                    if status in ("2","3") or mode == "9":
                        self.assertEqual(out.read_text(), "")
                    else:
                        self.assertIn("ready=true", out.read_text())

    def test_gitleaks_sanitizes_secret_evidence(self):
        source = script("gitleaks", "gitleaks", "Scan Git history (redacted; no license token)")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            stub = bin_dir / "docker"
            stub.write_text("""#!/bin/bash
cat > "$RUNNER_TEMP/gitleaks-report/results.sarif" <<'SARIF'
{"version":"2.1.0","runs":[{"results":[{"locations":[{"physicalLocation":{"region":{"snippet":{"text":"FAKE_SECRET"}}}}],"partialFingerprints":{"commitSha":"fixture","commitMessage":"FAKE_SECRET","email":"fixture@example.invalid","author":"fixture"}}]}]}
SARIF
exit 42
""")
            stub.chmod(0o755)
            for enforce, expected in [("true",1),("false",0)]:
                out = root / "output"
                out.write_text("")
                env = {**os.environ, "PATH":f"{bin_dir}:{os.environ['PATH']}", "GITHUB_WORKSPACE":temp,
                       "RUNNER_TEMP":temp, "GITHUB_OUTPUT":str(out), "ENFORCE":enforce}
                result = subprocess.run(["bash","-e","-c",source], env=env, capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, expected, result.stderr)
                report = (root / "gitleaks.sarif").read_text()
                self.assertNotIn("FAKE_SECRET", report)
                self.assertNotIn("fixture@example.invalid", report)
                self.assertIn("ready=true", out.read_text())

    def test_release_gate_fails_when_signature_or_evidence_missing(self):
        gate = script("release-evidence", "release-gate", "Require complete release evidence")
        clean = dict(SCAN_SBOM="success", SIGN="success", VERIFY="success")
        self.assertEqual(run_shell(gate, **clean).returncode, 0)
        for job in clean:
            with self.subTest(job=job):
                self.assertNotEqual(run_shell(gate, **{**clean,job:"skipped"}).returncode, 0)

if __name__ == "__main__":
    unittest.main()
