# Security gate policy and response

| Finding / condition | Decision |
|---|---|
| Gitleaks potential secret | Block; triage and rotate confirmed credentials |
| Semgrep ERROR, HIGH or CRITICAL | Block; confirm exploitability and fix or approve narrowly scoped exception |
| Trivy HIGH or CRITICAL (including unfixed) | Block by default; report-only callers explicitly choose exit-code 0 |
| zizmor HIGH | Block workflow security risks |
| Hadolint error | Block; warnings reviewed during migration |
| Invalid or missing scanner evidence / tool execution failure | Block, even in report-only mode |
| Insecure Kubernetes workload or missing schema | Block; warnings need review |
| Image scan, SBOM, signer identity or signature failure | Block release |
| DAST baseline warnings/alerts | Investigate staging report; no live production scan |

## Exceptions

No automatic bypass is included. An exception requires an issue or reviewed risk record identifying the exact finding, affected component and digest/commit, accountable owner, reason, compensating controls, approver, expiry and remediation plan. Avoid global suppressions; do not grant an indefinite exception. Review suppressions and scanner configuration changes with security owners. Trivy intentionally ignores repository ignorefile by default in shared checks; Semgrep ignores inline nosem suppressions. Gitleaks and zizmor may honor repository policy/configuration, so protect scanner config and workflow paths through repository rules and review. A known historical leak should be rotated rather than hidden indiscriminately.

## Response

1. Stop the merge or deployment; record affected repository, commit and image digest.
2. Verify the finding in the restricted report, not by pasting secret values into issues.
3. For a confirmed leak, revoke or rotate the credential, investigate use, then remove the exposed material; review history with maintainers.
4. For a vulnerability, upgrade or patch, rerun all relevant checks, review SBOM and signature, and use a newly verified digest.
5. If deployed, follow incident response and rollback procedures. Avoid deleting or rewriting evidence.

The Trivy ecosystem compromise in March 2026 makes upgrading the old workflow reference especially important; the proposal uses patched setup-trivy v0.2.6 pinned to its reviewed commit and Trivy v0.70.0. Review historical CI runs, exposure and any impacted credentials against the vendor advisory; this patch does not imply a compromise occurred in this organization. Rotate if investigation indicates exposure.
