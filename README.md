# TTS-CMS — ICT802 Academic Prototype ##

**Project:** That's the Spirit Catholic Memorabilia E-Commerce Management System  
**Stack:** Python 3.11+, Flask, SQLAlchemy, PostgreSQL 16, Keycloak 26, Docker Compose  
**Data:** Synthetic/demo data only. Checkout is simulated; no real payment is collected.

## 1. Included features ##

### Customer portal
- Keycloak sign-in (OIDC) and sign-out; local demo authentication is available only when `AUTH_MODE=demo`.
- Product catalogue with text search, category and occasion filters.
- Product detail pages and stock-aware cart add/update/remove.
- Simulated checkout with stock revalidation, order reference and `SIMULATED` payment mode.
- Customer-specific order history.

### Administrator portal
- Create products and update price, stock and active status.
- Approve or reject pending orders. Rejected orders return the reserved stock.
- Sales/order KPIs, event-based view-to-cart and view-to-order rates, and a reproducible seven-day moving-average demand baseline.
- Audit records for product creation/update, simulated order creation and order decisions.

### Technical controls
- PostgreSQL persistence through SQLAlchemy; SQLite is used for local demo/test mode.
- Keycloak realm/client import configuration.
- Server-side admin role checks and customer-scoped cart/order queries.
- HTTP-only session cookies, SameSite=Lax, configurable Secure cookies and a 30-minute session lifetime.
- Local redirect validation for post-login navigation.

## 2. Start with Docker + Windows PowerShell

Prerequisites: Docker Desktop with Compose, Python 3.11 or newer, and a modern browser.

Open PowerShell in the extracted project root (the folder containing `docker-compose.yml`). Start PostgreSQL and Keycloak:

```powershell
docker compose up -d
docker compose ps
```

Create and activate the Python environment:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Set the application configuration and run Flask:

```powershell
$env:AUTH_MODE="keycloak"
$env:DATABASE_URL="postgresql+psycopg://ttscms:local-db-password@localhost:5432/ttscms"
$env:SECRET_KEY="replace-with-a-long-random-local-secret"
$env:OIDC_ISSUER_URL="http://localhost:8080/realms/ttscms"
$env:OIDC_CLIENT_ID="ttscms-web"
$env:OIDC_CLIENT_SECRET="ttscms-local-client-secret"
$env:OIDC_REDIRECT_URI="http://localhost:5000/auth/callback"
$env:COOKIE_SECURE="false"
python -m app.main
```

Open `http://localhost:5000`. Keycloak admin console: `http://localhost:8080`.

### Demo Keycloak accounts

- Customer: `customer1` / `Customer123!`
- Administrator: `admin1` / `Admin123!`

These credentials are for a local academic demonstration only. Change them and all default secrets before any shared or deployed use. Do not use real personal credentials.

