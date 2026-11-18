# Contributing

Requires Python 3.11 or newer.

~~~bash
python -m venv .venv
python -m pip install -e ".[dev]"
python -m ruff check .
python -m pytest
~~~

Contribution principles:
- Keep the application local-first, single-user and CLI-only.
- Use the Python standard library at runtime.
- Add type hints and focused tests for behavior changes.
- Keep deadline calculations deterministic and timezone-aware.
- Never infer or automate a reportability decision.
- Preserve event history for material case changes.
- Update JSON Schemas and documentation when the data model changes.
- Do not add telemetry, external APIs, cloud services, AI, regulator integrations, scanners or a web UI.

Explain behavior, data-model impact, test coverage and migration implications in pull requests. Never include real incident data or confidential identifiers in fixtures.
