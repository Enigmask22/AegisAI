import { Request, Router } from "express";

import { PythonApiClient } from "../clients/pythonApiClient";

function extractForwardHeaders(request: Request): Record<string, string> {
  const headers: Record<string, string> = {};
  const candidates = ["x-user-role", "x-tenant-id", "x-user-id"];

  for (const headerName of candidates) {
    const headerValue = request.header(headerName);
    if (typeof headerValue === "string" && headerValue.trim().length > 0) {
      headers[headerName] = headerValue;
    }
  }

  return headers;
}

export function createProxyRouter(client: PythonApiClient): Router {
  const router = Router();

  router.post("/chat/query", async (req, res) => {
    try {
      const result = await client.postJson(
        "/api/v1/chat/query",
        req.body,
        extractForwardHeaders(req),
      );
      res.json(result);
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Lỗi không xác định";
      res.status(502).json({ error: message });
    }
  });

  router.post("/intent/classify", async (req, res) => {
    try {
      const result = await client.postJson(
        "/api/v1/intent/classify",
        req.body,
        extractForwardHeaders(req),
      );
      res.json(result);
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Lỗi không xác định";
      res.status(502).json({ error: message });
    }
  });

  router.post("/insights/accounts/:accountId", async (req, res) => {
    try {
      const accountId = req.params.accountId;
      const result = await client.postJson(
        `/api/v1/insights/accounts/${accountId}`,
        req.body,
        extractForwardHeaders(req),
      );
      res.json(result);
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Lỗi không xác định";
      res.status(502).json({ error: message });
    }
  });

  router.post("/vlm/analyze", async (req, res) => {
    try {
      const result = await client.postJson(
        "/api/v1/vlm/analyze",
        req.body,
        extractForwardHeaders(req),
      );
      res.json(result);
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Lỗi không xác định";
      res.status(502).json({ error: message });
    }
  });

  return router;
}
