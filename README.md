# CI/CD Gurus | Security Workflow

Central, reusable GitHub Actions for the Notes application repositories. The security repository owns policy and reusable jobs; the service repositories keep their build and deployment workflows.

> **Rollout status:** the centralized workflow implementation is ready for staged adoption. Existing consumer repositories and deployment settings are not changed by this repository. Run hosted integration tests before enforcing the new gates in production.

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

## Browser dashboard

A read-only dashboard for the pipeline is in [dashboard/index.html](dashboard/index.html). It shows the four security stages, links to reusable workflows, the contribution split, and recent runs from this repository's public Actions API.

From the repository root, start a local static server:

```powershell
py -m http.server 8080 --directory dashboard
```

Then open http://localhost:8080. No packages or credentials are required. The live run panel needs an internet connection; the rest of the dashboard is static.

## Contribution history

The original security workflows and the later DevSecOps extension are credited separately. All ten historical revisions are indexed and preserved in the [original-workflows/ folder](original-workflows/README.md), grouped by contributor. The complete original implementation remains available in the [original security workflows archive](https://github.com/ci-cd-guru-s/security_workflow/tree/archive/original-security-workflows) at the pre-enhancement [commit](https://github.com/ci-cd-guru-s/security_workflow/commit/fa06f309e3ec5efc1772e59b701b142b7babbb9d). It is a historical reference, not a recommended production workflow revision.

### Original contributions

| Contributor | Work verified in Git history |
|---|---|
| [Bilal Adil](https://github.com/bilaladil736) | [Gitleaks secret scanning with SARIF](https://github.com/ci-cd-guru-s/security_workflow/commit/6c49a3e12f7edbf1cca5a4f5049cd9a2f97e5567), [reusable Semgrep scanning](https://github.com/ci-cd-guru-s/security_workflow/commit/512341cdb59134151cf22f1f507873ee055b4e00), [Gitleaks permissions](https://github.com/ci-cd-guru-s/security_workflow/commit/57ac5111aa4a9a4266dcef2b233390b56e9beaf5), [Semgrep permissions](https://github.com/ci-cd-guru-s/security_workflow/commit/c487319a53e88064107a546d03b97aa5c247e237), and [reusable Trivy workflow updates](https://github.com/ci-cd-guru-s/security_workflow/commit/fa06f309e3ec5efc1772e59b701b142b7babbb9d). |
| [Fahad Ali](https://github.com/fahadAli195) | [Initial Trivy dependency scanner](https://github.com/ci-cd-guru-s/security_workflow/commit/9441f54c95161d299e687192b27bb93dd48c57e1) and [workflow_call refactor](https://github.com/ci-cd-guru-s/security_workflow/commit/c4dc3880ce4ab7c74b8c91d8fa0efe2e15d185a2). |
| [mujeebllc](https://github.com/mujeebllc) | [Initial repository CI commit](https://github.com/ci-cd-guru-s/security_workflow/commit/a0bd3a71f1bc561be8bcc288938a9055b7b89490). |

### DevSecOps extension — Hassan Ali

| Contributor | Work verified in Git history |
|---|---|
| **[Hassan Ali](https://github.com/hassanali-30)** | [Centralized DevSecOps enhancement](https://github.com/ci-cd-guru-s/security_workflow/commit/915776bf299fdd9b67724d692c871d8d65584eb5): security architecture, hardened reusable scanners, security and release gates, SBOM, Cosign signing, Kubernetes validation, staging DAST, documentation and automated contract tests. |

The [enhancement commit](https://github.com/ci-cd-guru-s/security_workflow/commit/915776bf299fdd9b67724d692c871d8d65584eb5), recorded under [Hassan Ali (hassanali-30)](https://github.com/hassanali-30), extends the original work with security gates, scanner hardening, container release evidence, SBOM, signing and verification, Kubernetes validation, staging DAST, documentation and contract tests. The changes were integrated in [pull request #1](https://github.com/ci-cd-guru-s/security_workflow/pull/1).

The original authors' commits remain in the repository history; this extension does not replace their attribution.

## Available workflows

The original Gitleaks, Semgrep, and Trivy dependency workflow paths are retained. The additional Trivy compatibility entry point supports existing callers referring to `trivy.yml`.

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

## Secure development lifecycle

| Phase | Security activities |
|---|---|
| 1. Security design | Data classification, role-based authorization, secure authentication, privacy and threat modeling |
| 2. Development | Pull-request review, secret detection, static analysis, dependency scanning and security tests |
| 3. Security assessment | API and web application testing, vulnerability assessment and remediation |
| 4. Release | Container scanning, immutable digests, SBOM, signing and verification |
| 5. Deployment | Kubernetes access controls, network isolation, TLS, protected secrets, backup and controlled GitOps |
| 6. Operations | Security monitoring, vulnerability management, incident handling, logging and recovery validation |

Application-layer and operational controls require implementation in their respective services and infrastructure. The shared workflow repository does not deploy or configure them automatically.

## Integration

Use `examples/` as templates. Replace `REVIEWED_COMMIT_SHA` with the full SHA of the central repository commit approved for production. Do **not** use `@main` for new consumers. Set caller permissions to the permissions requested by the called workflow. Configure GitHub code scanning before enabling SARIF; pass `upload-sarif: false` to retain run artifacts only when code scanning is unavailable. Do not use `secrets: inherit` for new scanning callers.

Existing callers passing Trivy `exit-code: '0'` remain report-only for vulnerability findings; execution failures still fail. The default for new Trivy calls is deliberately changed from report-only to blocking. Gitleaks and Semgrep also enforce blocking by default. Test existing workflows and triage their findings before enabling required checks.

See [architecture and adoption](docs/SECURITY_FLOW.md), [policy and incident response](docs/SECURITY_POLICY.md), [validation checklist](docs/VALIDATION.md), and [security disclosure](SECURITY.md).

## Quick start

Add a workflow such as `.github/workflows/security.yml` to a **consumer repository** after the security team has approved the central workflow revision. This example pins the reviewed initial implementation commit rather than a floating branch.

```yaml
name: Source security
on:
  pull_request:
    branches: [main]
  push:
    branches: [main]
  schedule:
    - cron: '23 2 * * 1'

permissions:
  contents: read
  actions: read
  security-events: write

jobs:
  security:
    uses: ci-cd-guru-s/security_workflow/.github/workflows/security.yml@915776bf299fdd9b67724d692c871d8d65584eb5
    with:
      dockerfile: Dockerfile
      scan-config: true
      upload-sarif: true
```

Set `dockerfile: ''` when the repository does not contain a Dockerfile. If GitHub code scanning is unavailable, set `upload-sarif: false`. No inherited secrets are needed by the source security gate.

### Repository integration

| Consumer repository | Recommended integration |
|---|---|
| [notes-frontend](https://github.com/ci-cd-guru-s/notes-frontend) | [Source security example](examples/notes-frontend.yml); scan and verify the container before updating GitOps |
| [note-backend](https://github.com/ci-cd-guru-s/note-backend) | [Source security example](examples/note-backend.yml); retain API tests and dependency audit |
| [notes-database](https://github.com/ci-cd-guru-s/notes-database) | [Source security example](examples/notes-database.yml); scan the database image and verify its digest |
| [notes-gitops](https://github.com/ci-cd-guru-s/notes-gitops) | [GitOps example](examples/notes-gitops.yml); validate manifests and verify trusted image signatures |

For protected release builds, see the [release job example](examples/release-jobs.yml). The release gate runs after publishing an immutable GHCR image digest and must succeed before creating a GitOps update. The [staging DAST example](examples/staging-dast.yml) requires explicit authorization and a configured staging URL.

## Findings and evidence

- Required scanners and gates fail when they encounter blocking findings, execution errors, or invalid required evidence.
- Validated reports are retained as workflow artifacts for 14 days; supported SARIF findings can also appear in the GitHub Security tab when enabled.
- Secret findings are sanitized before report upload. Confirmed credentials must be revoked or rotated, not copied into public issues.
- Exceptions require documented risk acceptance, a named owner, a narrow scope, and an expiry date. See the [security policy](docs/SECURITY_POLICY.md).

## Adoption checklist

- [ ] Run contract tests and review upstream scanner versions and action pins.
- [ ] Run hosted smoke tests in a disposable repository, including failing scan fixtures.
- [ ] Approve the central workflow revision and pin callers to its commit SHA.
- [ ] Enable applicable code scanning and GHCR package permissions.
- [ ] Require the source and release gates on the appropriate protected branches.
- [ ] Vendor CRD schemas matching the deployed Kubernetes extensions and verify trusted image identities.
- [ ] Authorize and configure staging DAST separately.

The shared repository does not automatically alter or deploy any consumer repository. Report security concerns privately to maintainers; never publish credentials, personal data, internal infrastructure details, or sensitive logs in public issues. Existing release and GitOps workflows must be integrated and tested by their maintainers.

## Local tests

```sh
python -m pip install PyYAML==6.0.2
python -m unittest discover -s tests -v
```

These tests validate workflow structure, action pins, shell syntax and fail-closed guard behavior. They do not replace GitHub-hosted integration runs.
