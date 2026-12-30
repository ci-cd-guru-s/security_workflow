# Notes application security design

The organization has separate frontend, backend, database, GitOps, and reusable security repositories. This proposal changes only `security_workflow`. Caller examples are review material, not changes to those repositories.

## Integration map

| Repository | Existing role | Recommended added gate |
|---|---|---|
| notes-frontend | Static frontend and Nginx container, pushed to GHCR; GitOps update | Central source gate, container build/scan before publication, digest evidence before GitOps PR |
| note-backend | Node API, tests/dependency audit, Docker image, Cosign, GitOps update | Central source gate before tests/build, release evidence gate after publish; retain existing test/audit and secure build |
| notes-database | MySQL container and schema, GHCR publication | Central source gate, scan locally built image, digest SBOM and signature; restrict database secrets |
| notes-gitops | Kustomize base with Argo Rollouts for frontend/backend and database StatefulSet; ExternalSecret/Vault integration | Render manifests, validate built-in and custom CRD schemas, policy checks, verify image signatures by known identity before approved rollout |
| security_workflow | Shared scanner definitions | Contract tests, reviewed immutable refs, Dependabot updates, controlled release |

## 1. Pull request

Parallel checks are Gitleaks, Semgrep, Trivy filesystem, Trivy configuration, zizmor, and optional Dockerfile lint. Keep build and tests separate; require the stable Security Gate check and application tests before merging. Cancel outdated PR runs in callers if desired. No registry write, release OIDC, deploy credentials, or cluster access belongs in PR jobs. Do not use pull_request_target to run untrusted code.

## 2. Build and release

Build locally in the same job that scans the image (an image in one GitHub runner is not present in another runner). Keep the current service-repository build steps and move their high/critical scan before push. For example use a reviewed Trivy installation and run `trivy image --scanners vuln --severity HIGH,CRITICAL --exit-code 1 local-image:ci`. Do not ignore unfixed vulnerabilities silently.

On a protected default-branch push, publish to GHCR, obtain the registry digest from the build/push output, then call release-evidence.yml with the full digest reference. That separate workflow pulls the published artifact, scans it, generates CycloneDX, signs it keylessly and checks the exact expected certificate identity and GitHub OIDC issuer. Only after success may the caller create a GitOps PR. Publishing before signing means an image may exist in GHCR while blocked from rollout; the deployment gate is therefore essential. Do not deploy by tag.

The expected signer identity must be configured from your trusted release workflow path and actual Fulcio certificate, not derived from an attacker-controlled manifest. Validate on a test release first; reusable workflow identity claims need checking. Private packages must grant the calling repository access. Signing needs packages:write and id-token:write only in the trusted release job.

## 3. GitOps / deployment

Render `kubernetes/notes-app/base` or a real environment overlay, then validate Kubernetes schemas. Vendor vetted CRD schemas matching installed Argo Rollouts and External Secrets versions under `schemas/<group>/<Kind>_<version>.json`; do not skip unknown/missing schema errors. Kubeconform default built-in schema source is remote; pin or mirror the schema set before strict production enforcement if reproducibility is required.

The workload policy recognizes Pod, Deployment, StatefulSet, DaemonSet, ReplicaSet, Job, CronJob and Argo Rollout. It blocks mutable image references, privileged workloads, explicit root or privilege escalation, added Linux capabilities, host namespaces and hostPath. Missing resource limits, runAsNonRoot, and explicit false privilege escalation are warnings in this initial migration policy. Treat those warnings as remediation items; tighten after verifying Nginx, Node and MySQL run safely.

For every image referenced by the GitOps PR, use verify-image.yml with a trusted expected producer identity from a protected mapping. The workflow verifies one supplied digest, not all rendered images automatically. Require verification for all images as a separate GitOps check before enabling sync. Never take the certificate identity from the same untrusted PR as the image.

Use staged rollout health checks (frontend canary, backend blue/green), database backup/restore readiness, and rollback to the previous verified digest. Do not run kubectl apply, change Vault or Argo CD settings from this security repository.

## 4. Post-deploy

DAST is opt-in: infrastructure owner sets SECURITY_DAST_URL to an approved staging HTTPS origin with trailing slash. A protected-branch **manual** run performs a short ZAP passive baseline crawl; no active scan, issue creation, or automatic production target. Confirm authorization and data-handling before running.

Runtime controls are a deployment-team follow-up: Falco or equivalent workload event monitoring, Kubernetes audit logs, Wazuh/SIEM forwarding, admission enforcement (e.g., Kyverno verifyImages), namespace NetworkPolicies, restricted service accounts, External Secrets health, Vault TLS, and response playbooks. No runtime agent or admission policy is installed by this patch.

## 5. Recurring scans

The example caller schedules a weekly source scan on the default branch. Schedule image-digest rescans in a trusted caller as well, using a read-only package token. Review changed vulnerability DB findings and open remediation tickets. Retain reports for 14 days and export required audit evidence separately under organization policy.

## Reference material

- GitHub secure use: https://docs.github.com/en/actions/reference/security/secure-use
- Reusable workflows: https://docs.github.com/en/actions/sharing-automations/reusing-workflows
- Trivy supply-chain advisory and patched installer: https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23
- Semgrep CE: https://docs.semgrep.dev/customize-semgrep-ce
- zizmor: https://docs.zizmor.sh/usage/
- Cosign verify: https://docs.sigstore.dev/cosign/verifying/verify/
- Kubeconform: https://github.com/yannh/kubeconform
- ZAP baseline: https://www.zaproxy.org/docs/docker/baseline-scan/
