# Testing status — updated 25 December 2026

## Automated test result

The 15-test Flask demo-mode suite was executed against isolated in-memory SQLite databases after replacing deprecated SQLAlchemy `Query.get()` calls with `db.session.get()` / `db.get_or_404()`, switching timestamp generation to timezone-aware UTC values, and disposing each test database engine during fixture cleanup.

Verified in the preparation runtime:

```text
15 passed
```

Strict warning run (warnings promoted to errors) also completed:

```text
15 passed
```

The preparation runtime could not load the Windows virtual-environment cryptography binary on Linux. For these demo-mode tests only, an ephemeral OAuth client shim was used so the unused live OIDC client was not imported. This shim is not included in the submission ZIP. Therefore these results verify application demo-mode tests, not live Keycloak authentication.

## Commands for the team's Windows environment

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python -W error -m pytest -q
```

Capture the actual output from the team's machine. If a pytest plugin emits its own environment warning, identify/configure that plugin rather than suppressing application warnings.

## Manual integration checks still required

- Start PostgreSQL and Keycloak with Docker Compose.
- Verify Keycloak login, invalid credentials, logout, and a fresh login prompt.
- Verify customer/admin role mapping using the imported realm.
- Capture populated audit records and reconcile analytics counts with actual recorded events.
- Run each manual test and non-functional test in the assessment test plan; retain screenshots/logs.
- Perform performance measurements and an accessibility audit if those are assessed.

Do not describe the automated suite as proof of live Keycloak/PostgreSQL integration or full assessment compliance.
