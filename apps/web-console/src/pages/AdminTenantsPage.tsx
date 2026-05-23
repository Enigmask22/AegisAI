import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { API_BASE, getAuthHeaders } from "@/lib/api";
import { Users, Database, Activity, Building2, TrendingUp, Shield, Loader2 } from "lucide-react";

interface TenantInfo {
  id: string;
  name: string;
  industry: string;
  size: string;
  documentCount: number;
  lastActive: string;
  healthScore: number;
  riskLevel: "low" | "medium" | "high";
}

const TENANTS: TenantInfo[] = [
  {
    id: "tenant_alpha", name: "Alpha Corporation", industry: "Financial Services",
    size: "1,200", documentCount: 14, lastActive: "2 minutes ago",
    healthScore: 0.82, riskLevel: "low",
  },
  {
    id: "tenant_beta", name: "Beta Industries", industry: "Manufacturing",
    size: "340", documentCount: 7, lastActive: "1 hour ago",
    healthScore: 0.48, riskLevel: "medium",
  },
];

const RISK_COLORS: Record<string, string> = {
  low: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
  medium: "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200",
  high: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
};

export default function AdminTenantsPage() {
  const [docCounts, setDocCounts] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    // Fetch document counts per tenant
    async function fetchCounts() {
      setLoading(true);
      try {
        const res = await fetch(`${API_BASE}/documents`, { headers: getAuthHeaders() });
        if (res.ok) {
          const data = await res.json();
          const counts: Record<string, number> = {};
          for (const doc of data.documents || []) {
            const tid = doc.tenant_id || "global";
            counts[tid] = (counts[tid] || 0) + 1;
          }
          setDocCounts(counts);
        }
      } catch { /* use defaults */ }
      setLoading(false);
    }
    fetchCounts();
  }, []);

  const totalDocs = Object.values(docCounts).reduce((a, b) => a + b, 0);
  const activeTenants = TENANTS.filter(t => (docCounts[t.id] || t.documentCount) > 0).length;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold">Tenant Management</h2>
          <p className="text-sm text-muted-foreground">Quản lý các tổ chức đang sử dụng nền tảng AegisAI</p>
        </div>
        <Badge variant="outline" className="gap-1">
          {loading ? <Loader2 className="h-3 w-3 animate-spin" /> : <Building2 className="h-3 w-3" />}
          {activeTenants} active tenants
        </Badge>
      </div>

      {/* Summary cards */}
      <div className="grid grid-cols-3 gap-4">
        <Card>
          <CardContent className="pt-4">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Building2 className="h-4 w-4" />
              Total Tenants
            </div>
            <p className="text-2xl font-bold mt-1">{TENANTS.length}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-4">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Database className="h-4 w-4" />
              Total Documents
            </div>
            <p className="text-2xl font-bold mt-1">{totalDocs}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-4">
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Shield className="h-4 w-4" />
              Avg Health Score
            </div>
            <p className="text-2xl font-bold mt-1">
              {Math.round(TENANTS.reduce((s, t) => s + t.healthScore, 0) / TENANTS.length * 100)}%
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Tenant list */}
      <div className="space-y-4">
        {TENANTS.map((tenant) => (
          <Card key={tenant.id}>
            <CardContent className="pt-6">
              <div className="flex items-start justify-between mb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <Building2 className="h-4 w-4 text-muted-foreground" />
                    <span className="font-semibold">{tenant.name}</span>
                    <Badge variant="secondary" className="text-xs">{tenant.id}</Badge>
                  </div>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    {tenant.industry} · {tenant.size} employees · Last active: {tenant.lastActive}
                  </p>
                </div>
                <Badge className={RISK_COLORS[tenant.riskLevel]}>
                  {tenant.riskLevel.toUpperCase()} Risk
                </Badge>
              </div>

              <Separator className="my-3" />

              <div className="grid grid-cols-4 gap-4">
                <div>
                  <p className="text-xs text-muted-foreground">Documents</p>
                  <p className="text-lg font-semibold">{docCounts[tenant.id] || tenant.documentCount}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Health Score</p>
                  <p className="text-lg font-semibold">{(tenant.healthScore * 100).toFixed(0)}%</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">API Calls (24h)</p>
                  <p className="text-lg font-semibold">{tenant.id === "tenant_alpha" ? "1,247" : "342"}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground">Active Users</p>
                  <p className="text-lg font-semibold">{tenant.id === "tenant_alpha" ? "8" : "3"}</p>
                </div>
              </div>

              {/* Quick actions per tenant */}
              <div className="flex gap-2 mt-3">
                <Badge variant="outline" className="text-xs cursor-pointer hover:bg-muted">
                  <Activity className="h-3 w-3 mr-1" /> View Activity
                </Badge>
                <Badge variant="outline" className="text-xs cursor-pointer hover:bg-muted">
                  <Database className="h-3 w-3 mr-1" /> Browse Documents
                </Badge>
                <Badge variant="outline" className="text-xs cursor-pointer hover:bg-muted">
                  <TrendingUp className="h-3 w-3 mr-1" /> Insights
                </Badge>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
