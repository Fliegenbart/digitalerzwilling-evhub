# Digitaler Zwilling Bundeswehr - Hybrid HIL Deployment

Dieses Repository ist auf **Hybrid-HIL** ausgelegt:

- Backend/Twin-Core API auf dem Lab-Server (Docker Compose)
- Operator-UI auf Vercel (Vite/React)

## Struktur

- `backend/` FastAPI Twin-Core Service
- `hil-stage1.jsx` Operator Console Hauptkomponente
- `docker-compose.yml` Lab-Server Deployment
- `deploy/nginx/api-twin.conf` Nginx Reverse-Proxy mit IP-Allowlist
- `deploy/caddy/Caddyfile` Caddy-Alternative
- `deploy/firewall/ufw-rules.sh` Firewall-Baseline
- `deploy/checks/cors-smoke.sh` CORS Smoke-Check

## 1) Lab-Server starten

```bash
cp .env.example .env
# .env anpassen (Origins und ggf. Data Dir)

mkdir -p /srv/twin/data
docker compose build
docker compose up -d
```

API sollte lokal nur über Loopback erreichbar sein (`127.0.0.1:8000`).

## 2) Reverse Proxy + TLS

1. Nginx-Konfiguration aus `deploy/nginx/api-twin.conf` übernehmen.
2. Zertifikat für `api-twin.<deine-domain>` einrichten.
3. IP-Allowlist mit echten Office/Lab-Egress-IP-Ranges ersetzen.
4. App-Port `8000` nicht öffentlich freigeben.

## 3) UI lokal testen

```bash
npm install
npm run dev
```

Optionale API-Basis-URL:

```bash
VITE_TWIN_API_BASE_URL=https://api-twin.example.com npm run dev
```

Alternativ über Runtime-Datei (`public/runtime-config.js`) mit:

```js
window.__TWIN_CONFIG__ = { apiBaseUrl: "https://api-twin.example.com" };
```

## 4) UI auf Vercel deployen

Preview-Deploy:

```bash
npm run deploy:preview
```

In Vercel Environment Variables setzen:

- `VITE_TWIN_API_BASE_URL=https://api-twin.<deine-domain>`

## 5) Betriebschecks

```bash
curl https://api-twin.<deine-domain>/api/v1/health
curl https://api-twin.<deine-domain>/api/v1/ready
curl https://api-twin.<deine-domain>/api/v1/runs/<run_id>/safety
./deploy/checks/cors-smoke.sh https://api-twin.<deine-domain> https://<deine-vercel-domain>
```

## 6) Gate A Stabilitätstest (sim)

```bash
cd backend
python scripts/gate_a_sim_runs.py --base-url https://api-twin.<deine-domain> --runs 100
```

## Wichtige Defaults dieser Phase

- Single instance
- Uvicorn `--workers 1`
- FileStorage auf `/srv/twin/data`
- Keine API-Auth (Absicherung durch TLS + IP-Allowlist + CORS)
- Adapter-Rollout stufenweise (`sim://` zuerst, Live-Adapter nach Gate)

## Phase-1 Hardening (OT + Audit)

- CSV-Export API: `GET /api/v1/runs/{run_id}/telemetry.csv`
- Safety-API: `GET /api/v1/runs/{run_id}/safety`
- Audit-Fingerprint (SHA-256) in `RunSummary` + PDF-Report
- Tick-Drift-Metriken (`avg`, `max`, `p99`) in Summary/Report
- Watchdog-Zusammenfassung in Run-Record/Safety-API

Dokumente:

- `/Users/davidwegener/Desktop/TestingLab/DigitalerZwillingBundeswehr/docs/OT_SAFETY_RUNBOOK.md`
- `/Users/davidwegener/Desktop/TestingLab/DigitalerZwillingBundeswehr/docs/COMTRADE_ROADMAP.md`
