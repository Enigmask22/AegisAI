import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { apiGet, apiGetText } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import { Activity, Server, Cpu, CheckCircle2, XCircle, RefreshCw } from "lucide-react";

interface ReadyResponse {
  status: string;
  checks: Record<string, string>;
}

export default function DashboardPage() {
  const { auth } = useAuth();
  const isAdmin = auth?.portalMode === "admin";
  const [health, setHealth] = useState<string>("?");
  const [ready, setReady] = useState<ReadyResponse | null>(null);
  const [readyError, setReadyError] = useState<string>("");
  const [metrics, setMetrics] = useState<string>("");

  useEffect(() => {
    refresh();
    const interval = setInterval(refresh, 15000);
    return () => clearInterval(interval);
  }, []);

  async function refresh() {
    try {
      const h = await apiGet<{ status: string }>("/health");
      setHealth(h.status);
    } catch { setHealth("down"); }

    try {
      const r = await apiGet<ReadyResponse>("/ready");
      setReady(r);
      setReadyError("");
    } catch (e) {
      setReady(null);
      setReadyError(e instanceof Error ? e.message : "Failed");
    }

    try {
      const m = await apiGetText("/metrics");
      setMetrics(m);
    } catch { setMetrics(""); }
  }

  const checksOk = ready ? Object.values(ready.checks).filter((v: string) => v === "ok" || v === "ready" || v === "loaded" || v === "not_loaded").length : 0;
  const checksTotal = ready ? Object.keys(ready.checks).length : 0;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold flex items-center gap-2">
          <Activity className="h-6 w-6" />
          {isAdmin ? "System Dashboard" : `${auth?.tenantName || "Enterprise"} Dashboard`}
        </h2>
        <Badge
          variant="outline"
          className="cursor-pointer hover:bg-accent"
          onClick={refresh}
        >
          <RefreshCw className="h-3 w-3 mr-1" /> Refresh
        </Badge>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Health</CardTitle>
            <Server className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              {health === "ok" ? (
                <CheckCircle2 className="h-5 w-5 text-green-500" />
              ) : (
                <XCircle className="h-5 w-5 text-red-500" />
              )}
              <span className="text-2xl font-bold">{health}</span>
            </div>
            <p className="text-xs text-muted-foreground mt-1">API liveness</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Readiness</CardTitle>
            <Cpu className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2">
              {ready?.status === "ready" ? (
                <CheckCircle2 className="h-5 w-5 text-green-500" />
              ) : (
                <XCircle className="h-5 w-5 text-red-500" />
              )}
              <span className="text-2xl font-bold">{ready?.status ?? "?"}</span>
            </div>
            <p className="text-xs text-muted-foreground mt-1">
              {ready ? `${checksOk}/${checksTotal} checks passing` : readyError || "Not available"}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Gateway</CardTitle>
            <Server className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{metrics ? "OK" : "—"}</div>
            <p className="text-xs text-muted-foreground mt-1">Metrics available</p>
          </CardContent>
        </Card>
      </div>

      {ready && (
        <Card>
          <CardHeader><CardTitle className="text-lg">Dependency Checks</CardTitle></CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {Object.entries(ready.checks).map(([name, status]) => (
                <div key={name} className="flex items-center justify-between p-3 rounded-md bg-muted">
                  <span className="text-sm font-medium">{name}</span>
                  <Badge variant={status === "ok" || status === "ready" || status === "loaded" || status === "not_loaded" ? "success" : "destructive"}>
                    {status}
                  </Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {metrics && (
        <Card>
          <CardHeader><CardTitle className="text-lg">Prometheus Metrics</CardTitle></CardHeader>
          <CardContent>
            <pre className="text-xs bg-muted p-4 rounded-md overflow-auto max-h-[300px] font-mono">
              {metrics}
            </pre>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
