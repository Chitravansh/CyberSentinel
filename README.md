# CyberSentinel - AI-powered Security Operations Center

## Overview

CyberSentinel is a distributed security operations platform built with **Graftcode** for Node.js-to-Python and backend integration. The project consists of:

### Architecture

| Component | Language | Port | Description |
|-----------|----------|------|-------------|
| **Incident Service** | Node.js/TypeScript | 8080 (`ws://localhost:8080/ws`) | Incident management, dashboard, events, response actions, audit logs |
| **Threat Engine** | Python | 8081 (`ws://localhost:8081/ws`) | Threat detection: classify severity, analyze events, recommend mitigations |
| **Frontend** | React + Vite | 5173 (`https://localhost:5173`) | Security Operations Center UI |

## Quick Start

### 1. Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (recommended) OR Node.js >= 22 and Python >= 3.10
- `npm` or `yarn`

### 2. Start the Gateways (Docker Recommended)

```bash
# From the project root
docker compose up -d
```

This starts:
- **Node gateway** on `ws://localhost:8080/ws` (port 80)
- **Python gateway** on `ws://localhost:8081/ws` (port 81 - Vision UI)

> **Note**: If not using Docker, see "Local gg hosting" below.

### 3. Install Frontend Dependencies

```bash
cd frontend
npm install
```

The graft packages are copied from `services/incident-service/node_modules/@graft/`:
- `@graft/npm-cybersentinel-incident-service`
- `@graft/pypi-cybersentinel-threat-engine_c2x6x4`

### 4. Start the Frontend

```bash
cd frontend
npm run dev
```

Frontend runs at: **https://localhost:5173**

### 5. Access the Application

Open your browser at `https://localhost:5173` - the CyberSentinel Dashboard will load and consume the Graftcode services.

## Development Without Docker (Local gg)

If you prefer not to use Docker:

### Start Node Gateway

```bash
cd services/incident-service
iwr https://grft.dev/get/gg | iex   # Windows
# OR: curl -fsSL https://grft.dev/get/gg | sh  # macOS/Linux
.\gg.exe --modules . --port 8080 --useContext=1 --http2Server=1 --http2Port 8989 --corsAllowedOrigins=*
```

### Start Python Gateway

```bash
cd services/threat-engine
iwr https://grft.dev/get/gg | iex   # Windows
# OR: curl -fsSL https://grft.dev/get/gg | sh  # macOS/Linux
.\gg.exe --modules ./ --port 8081 --useContext=1 --http2Server=1 --http2Port 8990 --corsAllowedOrigins=*
```

### Configure Frontend for Local Gateways

Edit `frontend/src/graft/config.ts`:
```ts
GraftConfig.host = "https://localhost:8989/h2";  // HTTP/2 endpoint from Vision
GraftConfig.stateless = true;
```

### Install Graft Packages from Gateway

With gateways running, get the install commands:
```bash
curl -sS --max-time 5 http://localhost:8080/npm
curl -sS --max-time 5 http://localhost:8081/npm
```

Install each with its own GUID registry (VERIFIED: single `npm install` from one registry 500s):
```bash
npm install --no-fund --no-audit --registry https://grft.dev/<GUID1>__free @graft/npm-cybersentinel-incident-service@1.0.0
npm install --no-fund --no-audit --registry https://grft.dev/<GUID2>__free @graft/pypi-cybersentinel-threat-engine_c2x6x4@1.0.0
```

## Project Structure

```
Paytm_BWA/
├── .clinerules/           # Graftcode architecture rules
├── .env                  # Environment variables (NEVER commit)
├── .graftcode/           # Graftcode configuration
├── gateway-*.log         # Gateway logs
├── services/
│   ├── incident-service/     # Node.js incident management
│   │   ├── src/              # TypeScript source
│   │   ├── package.json      # Dependencies (includes @graft packages)
│   │   └── dist/             # Compiled JS
│   └── threat-engine/        # Python threat detection
│       ├── threat_engine.py  # Main engine module
│       └── pyproject.toml    # Python package config
├── frontend/             # React + Vite frontend (NEW)
│   ├── src/
│   │   ├── graft/
│   │   │   ├── config.ts     # GraftConfig initialization
│   │   │   └── services.ts   # Service wrappers
│   │   ├── components/
│   │   │   └── DashboardPage.tsx
│   │   └── App.tsx
│   ├── vite.config.ts      # Vite + custom h2c-proxy middleware
│   └── node_modules/@graft/  # Copied graft packages
└── docker-compose.yml    # (create for Docker hosting)
```

## How It Works

### Backend-to-Backend (Graftcode)

The **incident-service** calls the **threat-engine** via Graftcode:

```ts
// incident-service/src/eventService.ts:115
const analysis = await ThreatEngine.analyzeEvent(securityEvent);
// Calls Python threat engine over WS: ws://localhost:8081/ws
```

### Frontend-Backend (Graftcode)

The **frontend** consumes both services via generated graft packages:

```tsx
// DashboardPage.tsx consumes grafts directly
const stats = await incident.getSecurityStats();
const events = await events.getSecurityEvents(8);
```

### Stateless Mode (Default for UI)

- `GraftConfig.stateless = true` - whole DTO passed by value in single round-trip
- Field accessors (`get_X()`) resolve synchronously after the network round-trip
- Only the top-level service call is `await`ed
- Auth headers via `GraftConfig.setHeaders()` / `GraftConfig.invokeWithHeaders()`

### When Gateway is Running

- Set `GraftConfig.host` to the gateway endpoint
- **HTTP/2 mode**: `https://host:port/h2` (supports auth headers from browser)
- **WS mode**: `ws://host:port/ws` (headers don't work over WS from browser - use HTTP/2 for auth)

### Frontend UI Binding Pattern

```tsx
// Read DTO fields synchronously (stateless mode)
return <div>{data?.get_Location() as string}: {data?.get_TempC() as number}°C</div>;

// Write locally, nudge re-render
data.set_FeelsLikeC(value);
forceRender((n) => n + 1);
```

## Development Commands

| Command | Description |
|---------|-------------|
| `cd frontend && npm run dev` | Start Vite dev server at https://localhost:5173 |
| `cd frontend && npm run build` | Build for production |
| `docker compose up -d` | Start both gateways in Docker |
| `cd services/incident-service && npm run build` | Build TypeScript to dist |
| `cd services/threat-engine` | Python engine (run via gg gateway) |

## Authentication (Optional)

To enable JWT/auth headers:

1. Obtain a JWT token
2. Set headers in the frontend config:

```ts
// frontend/src/graft/config.ts
GraftConfig.setHeaders({
  "Authorization": "Bearer your-jwt-token",
  "X-Tenant-Id": "your-tenant"
});
```

Or per-call:
```ts
const stats = await GraftConfig.invokeWithHeaders(
  () => incident.getSecurityStats(),
  { "Authorization": "Bearer other-token" }
);
```

> **NOTE**: From browser, use HTTP/2 mode (`https://host:port/h2`) for headers to reach the server. WebSocket cannot carry custom headers.

## Troubleshooting

### Frontend won't start / Vite errors

- Ensure `frontend/node_modules/@graft/` contains the graft packages (copied from `services/incident-service/node_modules/@graft/`)
- Run `npm run clean` if Vite was previously broken (frees port 5173)
- Restart Vite + hard-refresh browser (Ctrl+Shift+R) after graft package changes

### "GraftConfig.host is 'inmemory'" errors

- If gateways are running, change `GraftConfig.host` to the WS or HTTP/2 endpoint
- If running locally without gateways, `inmemory` mode is correct - grafts execute in-process

### auth headers not reaching server

- From browser: use **HTTP/2 mode** (`https://host:port/h2`), NOT WebSocket
- Ensure `--useContext=1` flag on gateway (populates `RequestContext.Current`)
- Ensure `--http2Server=1` and `--corsAllowedOrigins=*` on gateway

### 404 on /h2 endpoint

- Verify Vite config has custom h2c proxy middleware (not Vite's `server.proxy`)
- Ensure `:path` is rewritten to `/h2` (gg always serves grafts on `/h2`)
- Check gateway logs for actual listen ports (gg v1.3.0 serves Vision on same port as WS)