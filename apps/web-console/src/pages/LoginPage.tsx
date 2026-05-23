import { useState } from "react";
import { useAuth, type UserRole, type PortalMode, getTenantName } from "@/lib/AuthContext";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Shield, Building2, User, ArrowRight, Globe, Server } from "lucide-react";

const ENTERPRISE_TENANTS = [
  { id: "tenant_alpha", name: "Alpha Corporation", industry: "Financial Services", size: "1,200 employees" },
  { id: "tenant_beta", name: "Beta Industries", industry: "Manufacturing", size: "340 employees" },
];

const ENTERPRISE_ROLES: { id: UserRole; label: string; desc: string }[] = [
  { id: "sales", label: "Sales", desc: "Account insights, CRM pipeline, deal opportunities" },
  { id: "support", label: "Support", desc: "Knowledge base, ticket creation, SOP lookup" },
  { id: "legal", label: "Legal", desc: "Contract analysis, document review, compliance" },
  { id: "ops", label: "Operations", desc: "System health, process documentation, SOPs" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const [mode, setMode] = useState<PortalMode | null>(null);
  const [tenantId, setTenantId] = useState("");
  const [role, setRole] = useState<UserRole>("sales");
  const [userId, setUserId] = useState("");

  function handleLogin() {
    if (mode === "admin") {
      login({
        role: "admin",
        tenantId: "global",
        userId: userId || "admin_001",
        portalMode: "admin",
        tenantName: "AegisAI Admin",
      });
    } else if (mode === "enterprise" && tenantId) {
      login({
        role,
        tenantId,
        userId: userId || `${role}_${tenantId}`,
        portalMode: "enterprise",
        tenantName: getTenantName(tenantId),
      });
    }
  }

  // Step 0: Choose portal mode
  if (!mode) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 to-slate-800 p-6">
        <div className="max-w-md w-full space-y-6 text-center">
          <div className="space-y-2">
            <Shield className="h-12 w-12 mx-auto text-primary" />
            <h1 className="text-2xl font-bold text-white">AegisAI Enterprise Copilot</h1>
            <p className="text-sm text-slate-400">AI-powered enterprise intelligence platform</p>
          </div>

          <div className="grid gap-4">
            <button
              onClick={() => setMode("enterprise")}
              className="p-6 rounded-xl border border-slate-700 bg-slate-800/50 hover:bg-slate-800 hover:border-primary/50 transition-all text-left group"
            >
              <div className="flex items-center gap-3 mb-2">
                <Building2 className="h-6 w-6 text-blue-400 group-hover:text-blue-300" />
                <span className="text-lg font-semibold text-white">Enterprise Portal</span>
              </div>
              <p className="text-sm text-slate-400">
                Truy cập knowledge base, business insights, document analysis cho doanh nghiệp của bạn
              </p>
            </button>

            <button
              onClick={() => setMode("admin")}
              className="p-6 rounded-xl border border-slate-700 bg-slate-800/50 hover:bg-slate-800 hover:border-primary/50 transition-all text-left group"
            >
              <div className="flex items-center gap-3 mb-2">
                <Server className="h-6 w-6 text-emerald-400 group-hover:text-emerald-300" />
                <span className="text-lg font-semibold text-white">Admin Console</span>
              </div>
              <p className="text-sm text-slate-400">
                Quản lý tenants, giám sát hệ thống, cross-tenant analytics cho AegisAI operator
              </p>
            </button>
          </div>
        </div>
      </div>
    );
  }

  // Step 1a: Admin login (simple)
  if (mode === "admin") {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 to-slate-800 p-6">
        <Card className="max-w-md w-full">
          <CardHeader className="text-center">
            <Server className="h-8 w-8 mx-auto text-emerald-400 mb-2" />
            <CardTitle>Admin Console</CardTitle>
            <p className="text-sm text-muted-foreground">AegisAI platform administration</p>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="text-sm font-medium">Admin ID</label>
              <input
                className="w-full mt-1 px-3 py-2 border rounded-md text-sm bg-background"
                placeholder="admin_001"
                value={userId}
                onChange={(e) => setUserId(e.target.value)}
              />
            </div>
            <div className="bg-emerald-50 dark:bg-emerald-950 p-3 rounded-md text-xs text-emerald-700 dark:text-emerald-300 space-y-1">
              <p><strong>Access:</strong> Full system access</p>
              <p><strong>Tenant:</strong> Global (all tenants)</p>
              <p><strong>Capabilities:</strong> Tenant management, system health, cross-tenant analytics</p>
            </div>
            <Button onClick={handleLogin} className="w-full" size="lg">
              <ArrowRight className="h-4 w-4 mr-2" />
              Enter Admin Console
            </Button>
            <button onClick={() => setMode(null)} className="w-full text-xs text-muted-foreground hover:underline">
              ← Back to portal selection
            </button>
          </CardContent>
        </Card>
      </div>
    );
  }

  // Step 1b: Enterprise login
  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 to-slate-800 p-6">
      <Card className="max-w-md w-full">
        <CardHeader className="text-center">
          <Building2 className="h-8 w-8 mx-auto text-blue-400 mb-2" />
          <CardTitle>Enterprise Portal</CardTitle>
          <p className="text-sm text-muted-foreground">Select your organization and role</p>
        </CardHeader>
        <CardContent className="space-y-5">
          {/* Tenant selection */}
          <div>
            <label className="text-sm font-medium flex items-center gap-1">
              <Building2 className="h-3 w-3" /> Organization
            </label>
            <div className="mt-2 space-y-2">
              {ENTERPRISE_TENANTS.map((t) => (
                <button
                  key={t.id}
                  onClick={() => { setTenantId(t.id); setUserId(`${role}_${t.id}`); }}
                  className={`w-full p-3 rounded-lg border text-left transition-all ${
                    tenantId === t.id
                      ? "border-primary bg-primary/5 ring-1 ring-primary"
                      : "border-border hover:border-primary/30"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">{t.name}</span>
                    <span className="text-xs text-muted-foreground">{t.size}</span>
                  </div>
                  <span className="text-xs text-muted-foreground">{t.industry}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Role selection */}
          {tenantId && (
            <div>
              <label className="text-sm font-medium flex items-center gap-1">
                <User className="h-3 w-3" /> Your Role
              </label>
              <div className="mt-2 grid grid-cols-2 gap-2">
                {ENTERPRISE_ROLES.map((r) => (
                  <button
                    key={r.id}
                    onClick={() => { setRole(r.id); setUserId(`${r.id}_${tenantId}`); }}
                    className={`p-2 rounded-lg border text-left transition-all ${
                      role === r.id
                        ? "border-primary bg-primary/5 ring-1 ring-primary"
                        : "border-border hover:border-primary/30"
                    }`}
                  >
                    <span className="text-xs font-medium">{r.label}</span>
                    <p className="text-[10px] text-muted-foreground mt-0.5 line-clamp-2">{r.desc}</p>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Summary */}
          {tenantId && (
            <div className="bg-muted p-3 rounded-md text-xs space-y-1">
              <p><strong>Organization:</strong> {getTenantName(tenantId)}</p>
              <p><strong>Role:</strong> {role}</p>
              <p><strong>Data access:</strong> Tenant-scoped (isolated from other organizations)</p>
              <p><strong>Features:</strong> Documents, Chat, Business Insights, VLM, Intent</p>
            </div>
          )}

          <Button onClick={handleLogin} disabled={!tenantId} className="w-full" size="lg">
            <Globe className="h-4 w-4 mr-2" />
            Enter Enterprise Portal
          </Button>
          <button onClick={() => setMode(null)} className="w-full text-xs text-muted-foreground hover:underline">
            ← Back to portal selection
          </button>
        </CardContent>
      </Card>
    </div>
  );
}
