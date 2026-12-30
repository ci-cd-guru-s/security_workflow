# CI/CD Gurus | Security Workflow

Centralized, reusable GitHub Actions security workflows for the organization's application and GitOps repositories. The repository provides a common entry point for security scanning and a proposed DevSecOps architecture that extends checks from source code through release and deployment.

## Workflow architecture

```mermaid
flowchart TD
    A[Code change / Pull request] --> B[Source security checks]
    B --> C[Secret detection]
    B --> D[Static analysis]
    B --> E[Dependency vulnerability scanning]
    C --> F{Security Gate}
    D --> F
    E --> F
    F -->|Fail| G[Review and remediate]
    F -->|Pass| H[Build and test]
    H --> I[Container security scan]
    I --> J[Publish immutable image digest]
    J --> K[SBOM and signature verification]
    K --> L{Release Gate}
    L -->|Fail| G
    L -->|Pass| M[GitOps security validation]
    M --> N[Approved deployment]
    N --> O[Authorized staging testing]
    O --> P[Runtime security monitoring]
```

The diagram represents the **target security design**, not a claim that every control is active on the default branch.

## Current default branch

| Workflow | Purpose |
|---|---|
| [Gitleaks](.github/workflows/gitleaks.yml) | Secret detection in Git history |
| [Semgrep](.github/workflows/semgrep.yml) | Static application security testing (SAST) |
| [Trivy](.github/workflows/trivy-dependencies.yml) | Dependency, configuration and supported image scanning |

Existing reusable workflows expose a `workflow_call` interface and use SARIF reporting. Their current behavior and scanner versions remain unchanged by this README update. Review the implementation before relying on it as a mandatory production gate.

## Enhanced security workflow

The [hardened security workflow branch](https://github.com/ci-cd-guru-s/security_workflow/tree/feat/hardened-reusable-security-workflow) contains the proposed implementation of 14 workflow files, including:

| Security control | Technology |
|---|---|
| Secret detection | Gitleaks |
| Source code analysis | Semgrep |
| Dependency, image and configuration scanning | Trivy |
| GitHub Actions security | zizmor |
| Dockerfile linting | Hadolint |
| Software bill of materials | CycloneDX |
| Image signing and verification | Cosign |
| GitOps manifest validation | Kustomize and Kubeconform |
| Kubernetes workload security | Policy checks |
| Authorized staging security testing | OWASP ZAP |
| Required security and release gates | GitHub Actions |
| Action dependency updates | Dependabot |

The enhanced branch also provides a compatibility entry point for Trivy callers, evidence validation, artifact retention, pinned external action references, documentation, and automated contract tests. It is **not merged into main**. Hosted integration tests and approvals are required before production adoption.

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

## Repository integration

| Repository | Responsibility |
|---|---|
| [notes-frontend](https://github.com/ci-cd-guru-s/notes-frontend) | Frontend application and container build |
| [note-backend](https://github.com/ci-cd-guru-s/note-backend) | API, application tests and backend container |
| [notes-database](https://github.com/ci-cd-guru-s/notes-database) | Database image and schema |
| [notes-gitops](https://github.com/ci-cd-guru-s/notes-gitops) | Kubernetes manifests and GitOps delivery |

Integration examples are available in the enhanced branch. Consumers should pin an approved central workflow revision by full commit SHA, configure least-privilege permissions and code scanning, and validate findings in a test repository before enforcing required checks.

## Documentation

The enhanced branch includes the following review material:

- [Complete workflow README and quick start](https://github.com/ci-cd-guru-s/security_workflow/blob/feat/hardened-reusable-security-workflow/README.md)
- [Security architecture and adoption](https://github.com/ci-cd-guru-s/security_workflow/blob/feat/hardened-reusable-security-workflow/docs/SECURITY_FLOW.md)
- [Security policy and incident response](https://github.com/ci-cd-guru-s/security_workflow/blob/feat/hardened-reusable-security-workflow/docs/SECURITY_POLICY.md)
- [Testing and validation checklist](https://github.com/ci-cd-guru-s/security_workflow/blob/feat/hardened-reusable-security-workflow/docs/VALIDATION.md)
- [Consumer workflow examples](https://github.com/ci-cd-guru-s/security_workflow/tree/feat/hardened-reusable-security-workflow/examples)

## Reporting security issues

Report security issues privately to the repository maintainers. Do not publish credentials, confidential personnel data, internal infrastructure details, or sensitive logs in public issues.
