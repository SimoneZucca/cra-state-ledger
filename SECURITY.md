# Security Policy

## Supported versions
Security fixes target the latest release. This project is pre-1.0; use it with backups and an appropriate review process.

## Reporting a vulnerability
Do not publish sensitive exploit details in a public issue. Contact the repository owner through a private GitHub security advisory, where available, or another private channel already known to the reporter. Include affected version, environment, reproduction steps and potential impact.

## Data handling
- The local JSON store may contain confidential incident details.
- Restrict access to the store file and parent directory using OS permissions.
- Do not store credentials, secrets or unnecessary personal data in case descriptions or evidence references.
- Evidence references are strings; the application does not inspect, copy, upload or validate referenced files.
- Keep independent backups in a protected location.
- The JSON store is not encrypted. Use full-disk encryption or an approved encrypted volume where required.

## Scope
There is no network client, telemetry, cloud storage, external API, regulator integration, vulnerability scanner or web interface. Reports about the Python package, CLI parsing, file handling or data integrity are in scope.
