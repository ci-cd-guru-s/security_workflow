# CI/CD Gurus security workflows

Central, reusable GitHub Actions for the Notes application repositories. The security repository owns policy and reusable jobs; the service repositories keep their build and deployment workflows.

> **Rollout status:** this change is a proposed, review-ready implementation. It does not deploy a service, configure GHCR, modify Argo CD, change branch protection, or change a caller repository. Run the workflows on a test branch before enforcing them.

## Flow

```mermaid
flowchart TD
    PR[Pull request / code change] --> G[Central source security gate]
    G --> S[Secrets and SAST]
    G --> D[Dependency and IaC scan]
    G --> A[Workflow and Dockerfile audit]
    S --> Q{All required checks pass?}
    D --> Q
    A --> Q
    Q -->|No| F[Fix or formally review exception]
    Q -->|Yes| B[Tests and local image build/scan]
    B --> P[Protected branch publish to GHCR]
    P --> E[Scan exact published digest and create SBOM]
    E --> C[Sign and verify with Cosign]
    C --> R{Release Gate passes?}
    R -->|No| F
    R -->|Yes| M[GitOps PR references digest]
    M --> K[Render, validate CRD schemas and workload policy]
    K --> O[Approved Argo CD rollout]
    O --> Z[Authorized staging DAST and runtime monitoring]
```

## Available workflows

| File | Purpose | Blocking behavior |
|---|---|---|
| `security.yml` | Combined PR source security checks | Every required job must succeed |
| `gitleaks.yml` | Redacted Git history secret scanning, no commercial action license | Findings block by default |
| `semgrep.yml` | SAST (Semgrep CE) | ERROR/HIGH/CRITICAL findings block by default; analysis errors always block |
| `trivy-dependencies.yml` | Filesystem dependency, IaC config or published image scans | HIGH/CRITICAL by default; scanner errors always block |
| `trivy.yml` | Compatibility alias for existing frontend and database callers | Same inputs and behavior |
| `workflow-audit.yml` | zizmor offline GitHub Actions audit | HIGH findings block |
| `dockerfile.yml` | Hadolint for a repository-relative Dockerfile | Error findings block |
| `sbom.yml` | Scan published GHCR digest and produce CycloneDX SBOM | HIGH/CRITICAL or invalid/missing output blocks |
| `sign-image.yml` | Keyless Cosign signing and identity verification | Only protected default-branch push; exact digest and identity |
| `verify-image.yml` | Read-only Cosign signature verification | Invalid/missing signature blocks |
| `release-evidence.yml` | Scan and SBOM, sign, verify, then release gate | All three must succeed |
| `kubernetes.yml` | Kustomize render, Kubeconform schemas and workload policy | Invalid schema, mutable image, privileged or unsafe host access blocks |
| `dast.yml` | Explicitly configured, authorized HTTPS staging ZAP passive baseline | Manual protected-branch run only |
| `self-test.yml` | Offline workflow contract and policy checks | Test failure blocks |

## Integration

Use `examples/` as templates. Replace `REVIEWED_COMMIT_SHA` with the full SHA of the central repository commit approved for production. Do **not** use `@main` for new consumers. Set caller permissions to the permissions requested by the called workflow. Configure GitHub code scanning before enabling SARIF; pass `upload-sarif: false` to retain run artifacts only when code scanning is unavailable. Do not use `secrets: inherit` for new scanning callers.

Existing callers passing Trivy `exit-code: '0'` remain report-only for vulnerability findings; execution failures still fail. The default for new Trivy calls is deliberately changed from report-only to blocking. Gitleaks and Semgrep also enforce blocking by default. Test existing workflows and triage their findings before enabling required checks.

See [architecture and adoption](docs/SECURITY_FLOW.md), [policy and incident response](docs/SECURITY_POLICY.md), [validation checklist](docs/VALIDATION.md), and [security disclosure](SECURITY.md).

## Local tests

```sh
python -m pip install PyYAML==6.0.2
python -m unittest discover -s tests -v
```

These tests validate workflow structure, action pins, shell syntax and fail-closed guard behavior. They do not replace GitHub-hosted integration runs.
