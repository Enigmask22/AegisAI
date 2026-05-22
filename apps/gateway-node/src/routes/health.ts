import { Router } from "express";
import { createPythonApiClient } from "../clients/pythonApiClient";
import { getConfig } from "../config";

const config = getConfig();
const pythonClient = createPythonApiClient(config.pythonApiBaseUrl);

export const healthRouter = Router();

healthRouter.get("/health", (_req, res) => {
  res.json({ status: "ok", service: "gateway-node" });
});

healthRouter.get("/ready", async (_req, res) => {
  try {
    const result: { status: string; checks: Record<string, string> } =
      await pythonClient.getJson("/api/v1/ready");
    res.status(result.status === "degraded" ? 503 : 200).json(result);
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown error";
    res.status(502).json({ status: "degraded", checks: {}, error: message });
  }
});

healthRouter.get("/metrics", async (_req, res) => {
  try {
    const response = await fetch(`${config.pythonApiBaseUrl}/api/v1/metrics`);
    if (!response.ok) throw new Error(`Python API ${response.status}`);
    const body = await response.text();
    res.setHeader("Content-Type", response.headers.get("Content-Type") ?? "text/plain");
    res.end(body);
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown error";
    res.status(502).json({ error: message });
  }
});
