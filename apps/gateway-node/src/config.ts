import { resolve } from "path";

try {
  const dotenv = require("dotenv");
  dotenv.config({ path: resolve(__dirname, "../../../.env") });
} catch {
  // dotenv not installed — environment variables must be set externally
}

export type GatewayConfig = {
  port: number;
  pythonApiBaseUrl: string;
  authRequired: boolean;
};

export function getConfig(): GatewayConfig {
  return {
    port: Number(process.env.PORT ?? "8080"),
    pythonApiBaseUrl:
      process.env.PYTHON_API_BASE_URL ?? "http://127.0.0.1:8000",
    authRequired:
      (process.env.AUTH_REQUIRED ?? "true").toLowerCase() === "true",
  };
}
