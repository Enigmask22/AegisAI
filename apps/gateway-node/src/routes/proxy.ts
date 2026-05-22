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

  router.post("/chat/query/stream", async (req, res) => {
    try {
      const forwardHeaders = extractForwardHeaders(req);
      const pythonRes = await fetch(`${client.baseUrl}/api/v1/chat/query/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...forwardHeaders,
        },
        body: JSON.stringify(req.body),
      });

      if (!pythonRes.ok || !pythonRes.body) {
        const body = await pythonRes.text();
        res.status(502).json({ error: `Python API error ${pythonRes.status}: ${body}` });
        return;
      }

      res.setHeader("Content-Type", "text/event-stream");
      res.setHeader("Cache-Control", "no-cache");
      res.setHeader("Connection", "keep-alive");
      res.setHeader("X-Accel-Buffering", "no");
      res.flushHeaders();

      // Pipe the streaming response through to the client
      const reader = pythonRes.body.getReader();
      const decoder = new TextDecoder();
      const pump = async () => {
        try {
          while (true) {
            const { done, value } = await reader.read();
            if (done) {
              res.end();
              return;
            }
            res.write(decoder.decode(value, { stream: true }));
          }
        } catch {
          res.end();
        }
      };
      await pump();
    } catch (error) {
      if (!res.headersSent) {
        const message = error instanceof Error ? error.message : "Lỗi không xác định";
        res.status(502).json({ error: message });
      } else {
        res.end();
      }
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
      // VLM uses multipart file upload — pipe through to Python API
      const forwardHeaders = extractForwardHeaders(req);
      const pythonRes = await fetch(`${client.baseUrl}/api/v1/vlm/analyze`, {
        method: "POST",
        headers: forwardHeaders,
        body: req.body,
      });

      if (!pythonRes.ok) {
        const body = await pythonRes.text();
        res.status(502).json({ error: `Python API error ${pythonRes.status}: ${body}` });
        return;
      }

      // Forward the content-type from Python API
      const ct = pythonRes.headers.get("content-type");
      if (ct) res.setHeader("Content-Type", ct);
      res.json(await pythonRes.json());
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Lỗi không xác định";
      res.status(502).json({ error: message });
    }
  });

  router.get("/documents", async (req, res) => {
    try {
      const result = await client.getJson("/api/v1/documents", extractForwardHeaders(req));
      res.json(result);
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "Lỗi không xác định";
      res.status(502).json({ error: message });
    }
  });

  router.post("/documents/upload", async (req, res) => {
    try {
      const result = await client.postJson(
        "/api/v1/documents/upload",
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

  router.post("/documents", async (req, res) => {
    try {
      const result = await client.postJson(
        "/api/v1/documents",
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

  router.delete("/documents/:sourceId", async (req, res) => {
    try {
      const result = await client.deleteJson(
        `/api/v1/documents/${req.params.sourceId}`,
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
