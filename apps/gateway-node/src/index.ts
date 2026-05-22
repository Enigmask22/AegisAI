import express from "express";
import {
  collectDefaultMetrics,
  Counter,
  Histogram,
  Registry,
} from "prom-client";

import { createPythonApiClient } from "./clients/pythonApiClient";
import { getConfig } from "./config";
import { healthRouter } from "./routes/health";
import { createProxyRouter } from "./routes/proxy";

const app = express();
const config = getConfig();
const pythonClient = createPythonApiClient(config.pythonApiBaseUrl);
const metricsRegistry = new Registry();

collectDefaultMetrics({ register: metricsRegistry });

const requestCounter = new Counter({
  name: "http_requests_total",
  help: "Tong so request HTTP theo method/path/status",
  labelNames: ["job", "method", "path", "status"],
  registers: [metricsRegistry],
});

const requestDuration = new Histogram({
  name: "http_request_duration_seconds",
  help: "Phan bo latency HTTP theo method/path",
  labelNames: ["job", "method", "path"],
  buckets: [0.05, 0.1, 0.25, 0.5, 1, 2, 3, 5, 10],
  registers: [metricsRegistry],
});

app.use(express.json());

app.use((req, res, next) => {
  const end = requestDuration
    .labels("aegis-gateway", req.method, req.path)
    .startTimer();
  res.on("finish", () => {
    requestCounter
      .labels("aegis-gateway", req.method, req.path, String(res.statusCode))
      .inc();
    end();
  });
  next();
});

app.use((req, res, next) => {
  const publicPaths = new Set(["/api/v1/health", "/api/v1/ready", "/api/v1/metrics", "/metrics"]);
  if (!config.authRequired || publicPaths.has(req.path)) {
    return next();
  }

  const userRole = req.header("x-user-role");
  const tenantId = req.header("x-tenant-id");
  if (!userRole || !tenantId) {
    return res.status(401).json({
      error: "Missing authentication headers X-User-Role or X-Tenant-Id",
    });
  }

  // NOTE: In production, these headers MUST come from a verified JWT/OIDC
  // middleware, not directly from the client. See the security checklist.
  return next();
});

app.use("/api/v1", healthRouter);
app.use("/api/v1", createProxyRouter(pythonClient));

app.get("/metrics", async (_req, res) => {
  res.setHeader("Content-Type", metricsRegistry.contentType);
  const payload = await metricsRegistry.metrics();
  res.end(payload);
});

app.listen(config.port, () => {
  console.log(`Gateway chạy tại http://127.0.0.1:${config.port}`);
});
