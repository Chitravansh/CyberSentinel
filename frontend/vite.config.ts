import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import http2 from "node:http2";
import fs from "node:fs";
import path from "node:path";

// H2C upstream targets - map alias to container port
// These should match the gg services' h2c ports from Vision logs
const H2C_UPSTREAMS: Record<string, string> = {
  "/users/h2": "http://localhost:8080",   // incident-service container h2c
  "/threat-engine/h2": "http://localhost:8081",   // python threat-engine container h2c
};

// HTTP/2 request headers that are forbidden and must be dropped before h2c hop
const FORBIDDEN_H2_REQUEST_HEADERS = new Set([
  "connection", "keep-alive", "proxy-connection",
  "transfer-encoding", "upgrade", "host", "http2-settings",
]);

function buildH2RequestHeaders(req: any, alias: string) {
  let remainder = req.url.slice(alias.length);
  if (remainder === "/") remainder = "";                       // /users/h2/ → /h2 (not /h2/)
  return {
    ":method": req.method || "GET",
    ":path": `/h2${remainder}`,                                // ⭐ CRITICAL: gg listens on /h2
    ...Object.fromEntries(
      Object.entries(req.headers)
        .filter(([k]) => !FORBIDDEN_H2_REQUEST_HEADERS.has(k.toLowerCase()) && !k.startsWith(":"))
        .map(([k, v]) => [k.toLowerCase(), v])
    ),
  };
}

// Drop HTTP/2 pseudo-headers (":status", …) before writing the HTTP/1.1 response to the browser
function buildHttp1ResponseHeaders(h2Headers: any) {
  return Object.fromEntries(Object.entries(h2Headers).filter(([k]) => !k.startsWith(":")));
}

function h2cProxy() {
  return {
    name: "graft-h2c-proxy",
    configureServer(server: any) {
      server.middlewares.use((req: any, res: any, next: any) => {
        const alias = Object.keys(H2C_UPSTREAMS).find((a) => req.url?.startsWith(a));
        if (!alias) return next();
        const client = http2.connect(H2C_UPSTREAMS[alias]);           // h2c hop to the container
        const upstream = client.request(buildH2RequestHeaders(req, alias));
        req.pipe(upstream);
        upstream.on("response", (headers: any) => {
          res.writeHead(headers[":status"] || 200, buildHttp1ResponseHeaders(headers));
          upstream.pipe(res);
        });
        upstream.on("error", (e: any) => { res.statusCode = 502; res.end(String(e)); client.close(); });
        res.on("close", () => client.close());
      });
    },
  };
}

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": {
        target: "http://localhost:3002",
        changeOrigin: true,
        secure: false,
       
      },
    },
    strictPort: true,
    port: 5173,
  },
  resolve: {
    alias: {
      // Alias for node:http2 polyfill if needed
      "node:http2": "node:http2",
    },
  },
});