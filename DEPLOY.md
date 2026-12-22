# Deploying LIFELINE GRAPH

LIFELINE GRAPH runs on Python 3.10+ standard library only (zero external runtime packages required) and ships with strict, role-isolated authentication enabled by default.

## Security Model

- **Passwordless login is OFF by default** (`ALLOW_DEMO_LOGIN=false`). Calling `/api/auth/demo-login` returns `403 Forbidden`.
- **Unique password hashes per account**: PBKDF2-HMAC-SHA256 (100,000 iterations) with per-user random salts.
- **Role-locked portal login**: signing in via Admin, Company, or Supplier portal validates `expected_role` and rejects wrong-role accounts with `403`.
- **Entity-level ownership checks**: companies can only manage/view their own disruptions, relationships, and enquiries; suppliers can only respond to and view their own enquiries and opportunities; audit logs and reset controls are Admin-only.
- **Brute-force rate limiting**: 5 failed sign-in attempts per `(IP, email)` trigger a 60-second lockout (`429`).
- **Password rotation**: every signed-in user can rotate their password under **Settings → Account Security**, which revokes all other active sessions.
- **Security headers**: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`.

---

## Option 1: One-Click Cloud Deploy on Render.com (`render.yaml`)

1. Push the `lifeline-graph` folder to a GitHub repository.
2. Go to **Render Dashboard → New → Blueprint** and select your repo.
3. Render reads `render.yaml`, builds the Docker container, attaches a persistent `/data` disk, and auto-generates strong unique passwords for every seeded account.
4. View the generated passwords under **Environment** in your Render dashboard, then open your public HTTPS URL.

> Note: Render Blueprint `disk:` requires a Starter plan for persistent disks. On the Free plan, remove the `disk:` block if testing ephemerally (data resets on redeploy).

## Option 2: Docker / Docker Compose (Any VPS or Server)

```bash
cp .env.example .env
# Edit .env with strong passwords and your ALLOWED_ORIGINS domain
docker compose up -d --build
```

The app will be available on `http://your-server:8080` with SQLite data persisted in the `lifeline_data` Docker volume.

## Option 3: Railway / Fly.io / Heroku-style PaaS (`Procfile`)

1. Push the folder to GitHub and connect the repo to Railway / Heroku / Fly.io.
2. `Procfile` automatically starts `web: python server.py` binding to `0.0.0.0:$PORT`.
3. Set environment variables from `.env.example` (`ALLOW_DEMO_LOGIN=false`, unique passwords, and `LIFELINE_DB_PATH` pointing to a persistent volume if attached).

## Option 4: Local Windows / Linux Launch

- **Windows**: Double-click `start.bat`
- **Linux / macOS**: `chmod +x start.sh && ./start.sh`

## Production Scale-Up (PostgreSQL + PostGIS)

For multi-instance high-availability deployments, use the included `schema_postgres_postgis.sql` with PostgreSQL 15+ and PostGIS 3.3+ (`GEOGRAPHY(POINT, 4326)` GiST spatial indexes).
