# Validation and adoption checklist

## Before opening a pull request

- Review the patch, then push only a new topic branch of security_workflow.
- Run the offline tests and review all third-party action SHAs against their upstream releases. Action references in the real workflows are pinned to full commits; scanner Docker tags (Gitleaks/Hadolint/ZAP), pip package versions and Go module versions are explicit but not immutable image digests or fully hash-locked dependency sets. Resolve reviewed image digests and dependency hashes before production use.
- Review upstream scanner releases, advisories, Semgrep registry rule changes, Kubernetes schema sources, and transitive action code. These are additional supply-chain dependencies.
- Run actionlint and the actual hosted workflow on a test repository before enabling required status checks. The local environment has no Docker or hosted runners.

## Hosted smoke tests

1. Clean Node/static frontend/database fixtures: run all source scanners, verify evidence and SARIF upload (or disable upload in artifact-only mode).
2. Test a synthetic fake-secret fixture, a safe Semgrep test finding, and a known-vulnerable dependency manifest in a disposable repo. Confirm blocking exit and retained evidence. Do not put real secrets in fixtures.
3. Test a missing scanner or invalid configuration, failed DB download, malformed output, and fork PR. Verify the aggregate gate fails on errors and no write token or inherited secret is available.
4. Build an expendable container; scan before push, push to a test package, capture the digest, scan and generate CycloneDX, then sign/verify on a protected branch. Verify the wrong identity and mutable tag fail.
5. Vendor CRD schemas, run against a representative rendered overlay, confirm unsafe capability/hostPath/tag fixtures fail. Verify all producer signatures separately.
6. Only with written authorization and a configured staging origin, run manual ZAP baseline; review result and data retention. Do not target production.

## Rollout

Adopt one repository in a test branch first. After reviewing findings and compatibility, require the Security Gate and application CI checks on protected default branches. Require the Release Gate before creating GitOps PRs, and schema/policy plus producer signature checks before GitOps merge. Require reviewed changes to workflow files, scanner configuration, identity maps and CRD schemas. Configure code scanning and GHCR package permissions as needed.

No external repository, branch protection, organization settings, registry package, cluster, or deployment is changed by the package itself.
