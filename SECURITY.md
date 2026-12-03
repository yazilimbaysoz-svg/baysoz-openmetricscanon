<!-- Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon -->

# Security Policy

**Baysöz Labs — baysozlabs@proton.me**

## Supported versions

| Version | Supported |
| --- | --- |
| 1.x | Yes |
| < 1.0 | No |

## Reporting a vulnerability

Email **baysozlabs@proton.me** with:

1. A concise description and impact assessment.
2. A minimal reproducer payload (redact secrets and production labels).
3. The exact CLI version (`baysoz-openmetricscanon --version`), Python version and OS.
4. Whether the issue is parser correctness, denial of service, output injection or
   supply-chain related.

Do not open a public issue before coordinated disclosure. Baysöz Labs aims to acknowledge
within 5 business days and to provide a remediation timeline after triage.

## Security model

- The tool is **offline by design**: no network calls, no sockets, no service, no database,
  no local model, no telemetry upload.
- Input text is untrusted. Parsing is iterative and line-bounded; the tool does not execute
  input, deserialize objects or interpolate shell commands.
- Evidence strings are truncated in text output and escape-encoded in JSON/SARIF.
- Runtime dependencies: none. The supply chain surface is Python 3.13+ and the editable
  packaging backend only.
- CI runs pinned major-version GitHub Actions with explicit read permissions; publication
  credentials are not exposed to pull requests.

## Hardening guidance

- Treat `/metrics` snapshots as sensitive: label values can contain identifiers.
- Run the gate in a sandbox or ephemeral CI job with read-only repository permissions.
- Keep Python, `uv`, `ruff` and `semgrep` current.
- When uploading SARIF to code scanning, verify the source URI mapping matches the checkout.

## Out of scope

- Vulnerabilities in Prometheus, OpenTelemetry, Grafana or vendor platforms themselves.
- Misconfiguration of a live scrape target that this offline tool cannot observe.
- Social-engineering or credential-phishing reports.
- Findings that require executing untrusted code inside the parser process.

All reports and fixes are handled under the MIT license by Baysöz Labs.
