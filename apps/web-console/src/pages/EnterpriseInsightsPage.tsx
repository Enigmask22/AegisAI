import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { apiPost, getAuthDisplay } from "@/lib/api";
import { useAuth } from "@/lib/AuthContext";
import {
  TrendingUp, Loader2, ShieldAlert, Lightbulb, ListChecks, Link2,
  DollarSign, BarChart3, Users, Target, Building2,
} from "lucide-react";

interface InsightResponse {
  summary: string;
  risk_level: string;
  opportunities: string[];
  recommended_actions: string[];
  evidence_refs: string[];
}

const RISK_COLORS: Record<string, string> = {
  low: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
  medium: "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200",
  high: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
};

type InsightModule = "health" | "finance" | "crm";

const modules: { id: InsightModule; label: string; icon: React.ReactNode; desc: string }[] = [
  { id: "health", label: "Account Health", icon: <ShieldAlert className="h-4 w-4" />, desc: "Engagement, renewal risk, deal velocity" },
  { id: "finance", label: "Finance", icon: <DollarSign className="h-4 w-4" />, desc: "Revenue trends, cost analysis, growth forecasting" },
  { id: "crm", label: "CRM Pipeline", icon: <Users className="h-4 w-4" />, desc: "Deal stages, pipeline velocity, win rates" },
];

// Mock financial data per tenant
const FINANCE_DATA: Record<string, { mrr: string; growth: string; churn: string; ltv: string }> = {
  tenant_alpha: { mrr: "$142K", growth: "+12.4%", churn: "2.1%", ltv: "$48K" },
  tenant_beta: { mrr: "$38K", growth: "+4.7%", churn: "5.8%", ltv: "$12K" },
};

// Mock CRM pipeline data
const CRM_DATA: Record<string, { deals: number; pipeline: string; winRate: string; avgCycle: string }> = {
  tenant_alpha: { deals: 17, pipeline: "$2.4M", winRate: "34%", avgCycle: "45 days" },
  tenant_beta: { deals: 5, pipeline: "$320K", winRate: "22%", avgCycle: "68 days" },
};

export default function EnterpriseInsightsPage() {
  const { auth } = useAuth();
  const tenantId = auth?.tenantId || "tenant_alpha";
  const tenantName = auth?.tenantName || tenantId;

  const [activeModule, setActiveModule] = useState<InsightModule>("health");
  const [accountId, setAccountId] = useState(tenantId === "tenant_alpha" ? "acc_001" : "acc_002");
  const [windowDays, setWindowDays] = useState("30");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<InsightResponse | null>(null);
  const [error, setError] = useState("");

  async function generate() {
    setLoading(true);
    setError("");
    try {
      const res = await apiPost<{ window_days: number }, InsightResponse>(
        `/insights/accounts/${accountId}`,
        { window_days: parseInt(windowDays) || 30 }
      );
      setResult(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setLoading(false);
    }
  }

  const finance = FINANCE_DATA[tenantId] || FINANCE_DATA.tenant_alpha;
  const crm = CRM_DATA[tenantId] || CRM_DATA.tenant_alpha;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-bold">Business Insights</h2>
          <p className="text-sm text-muted-foreground">
            {tenantName} — Phân tích kinh doanh toàn diện
          </p>
        </div>
        <Badge variant="outline" className="gap-1">
          <Building2 className="h-3 w-3" />
          {tenantName}
        </Badge>
      </div>

      {/* Module tabs */}
      <div className="flex gap-2">
        {modules.map((m) => (
          <button
            key={m.id}
            onClick={() => { setActiveModule(m.id); setResult(null); setError(""); }}
            className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm transition-all ${
              activeModule === m.id
                ? "bg-primary text-primary-foreground shadow"
                : "bg-muted hover:bg-muted/70 text-muted-foreground"
            }`}
          >
            {m.icon}
            {m.label}
          </button>
        ))}
      </div>

      {/* Module: Account Health */}
      {activeModule === "health" && (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">{modules[0].desc}</p>
          <Card>
            <CardContent className="pt-6 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="text-sm font-medium">Account ID</label>
                  <Select value={accountId} onChange={(e) => setAccountId(e.target.value)}>
                    <option value="acc_001">acc_001 ({tenantName})</option>
                    <option value="acc_002">acc_002 ({tenantName})</option>
                    <option value="acc_003">acc_003 (Other)</option>
                  </Select>
                </div>
                <div>
                  <label className="text-sm font-medium">Window (days)</label>
                  <Input value={windowDays} onChange={(e) => setWindowDays(e.target.value)}
                    type="number" min="1" max="365" />
                </div>
              </div>
              <Button onClick={generate} disabled={loading} className="w-full">
                {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
                Generate Account Health Insights
              </Button>
              {error && <p className="text-sm text-destructive">{error}</p>}
            </CardContent>
          </Card>

          {result && <InsightResultCard result={result} />}
        </div>
      )}

      {/* Module: Finance */}
      {activeModule === "finance" && (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">{modules[1].desc}</p>
          <div className="grid grid-cols-4 gap-4">
            <MetricCard icon={<DollarSign />} label="MRR" value={finance.mrr} trend={finance.growth} />
            <MetricCard icon={<TrendingUp />} label="Growth (QoQ)" value={finance.growth} />
            <MetricCard icon={<BarChart3 />} label="Churn Rate" value={finance.churn} trend={tenantId === "tenant_alpha" ? "↓ 0.3%" : "↑ 1.2%"} />
            <MetricCard icon={<Target />} label="Avg LTV" value={finance.ltv} />
          </div>

          <Card>
            <CardHeader><CardTitle className="text-base">Revenue Forecast (6 months)</CardTitle></CardHeader>
            <CardContent>
              <div className="space-y-2">
                {[1, 2, 3, 4, 5, 6].map((m) => (
                  <div key={m} className="flex items-center gap-3">
                    <span className="text-xs text-muted-foreground w-16">Month {m}</span>
                    <div className="flex-1 bg-muted rounded-full h-4">
                      <div
                        className="bg-primary rounded-full h-4 transition-all"
                        style={{ width: `${Math.min(95, 55 + m * 7)}%` }}
                      />
                    </div>
                    <span className="text-xs font-medium w-16 text-right">
                      ${Math.round(parseInt(finance.mrr.replace(/[^0-9]/g, "")) * (1 + 0.03 * m)).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
              <Separator className="my-3" />
              <div className="grid grid-cols-2 gap-4 text-xs text-muted-foreground">
                <div>
                  <p className="font-medium text-foreground">Cost Optimization</p>
                  <p className="mt-0.5">Cloud infrastructure cost reduced 18% via auto-scaling. Recommend reserved instances for additional 12% savings.</p>
                </div>
                <div>
                  <p className="font-medium text-foreground">Revenue Opportunities</p>
                  <p className="mt-0.5">Expansion revenue potential: $85K from upsell packages. 3 accounts showing high intent signals.</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Module: CRM Pipeline */}
      {activeModule === "crm" && (
        <div className="space-y-4">
          <p className="text-sm text-muted-foreground">{modules[2].desc}</p>
          <div className="grid grid-cols-4 gap-4">
            <MetricCard icon={<Users />} label="Active Deals" value={String(crm.deals)} />
            <MetricCard icon={<DollarSign />} label="Pipeline Value" value={crm.pipeline} />
            <MetricCard icon={<Target />} label="Win Rate" value={crm.winRate} />
            <MetricCard icon={<BarChart3 />} label="Avg Deal Cycle" value={crm.avgCycle} />
          </div>

          <Card>
            <CardHeader><CardTitle className="text-base">Deal Stages</CardTitle></CardHeader>
            <CardContent>
              <div className="space-y-3">
                {[
                  { stage: "Discovery", count: crm.deals > 10 ? 7 : 2, color: "bg-blue-500" },
                  { stage: "Proposal", count: crm.deals > 10 ? 5 : 1, color: "bg-amber-500" },
                  { stage: "Negotiation", count: crm.deals > 10 ? 3 : 1, color: "bg-orange-500" },
                  { stage: "Closed Won", count: crm.deals > 10 ? 2 : 1, color: "bg-green-500" },
                ].map((s) => (
                  <div key={s.stage} className="flex items-center gap-3">
                    <span className="text-xs w-24">{s.stage}</span>
                    <div className="flex-1 bg-muted rounded-full h-5">
                      <div
                        className={`${s.color} rounded-full h-5 transition-all flex items-center justify-end pr-2`}
                        style={{ width: `${(s.count / (crm.deals > 10 ? 7 : 2)) * 100}%` }}
                      >
                        <span className="text-[10px] text-white font-medium">{s.count}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
              <Separator className="my-3" />
              <div className="text-xs text-muted-foreground">
                <p><strong>Stuck deals:</strong> 2 deals in Proposal stage &gt; 60 days without movement. Recommend CSM intervention.</p>
                <p className="mt-1"><strong>Next quarter forecast:</strong> {tenantId === "tenant_alpha" ? "$1.2M" : "$180K"} ({(crm.deals > 10 ? 65 : 40)}% confidence)</p>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}

function InsightResultCard({ result }: { result: InsightResponse }) {
  return (
    <Card>
      <CardContent className="pt-6 space-y-4">
        <div className="flex items-center gap-3">
          <ShieldAlert className="h-4 w-4 text-muted-foreground" />
          <span className="text-sm font-medium">Risk Level:</span>
          <Badge className={RISK_COLORS[result.risk_level] || ""}>
            {result.risk_level.toUpperCase()}
          </Badge>
        </div>
        <p className="text-sm leading-relaxed text-muted-foreground">{result.summary}</p>

        <div>
          <div className="flex items-center gap-2 mb-2">
            <Lightbulb className="h-4 w-4 text-amber-500" />
            <span className="text-sm font-medium">Opportunities</span>
          </div>
          <ul className="list-disc list-inside text-sm text-muted-foreground space-y-1">
            {result.opportunities.map((o, i) => <li key={i}>{o}</li>)}
          </ul>
        </div>

        <div>
          <div className="flex items-center gap-2 mb-2">
            <ListChecks className="h-4 w-4 text-blue-500" />
            <span className="text-sm font-medium">Recommended Actions</span>
          </div>
          <ul className="list-disc list-inside text-sm text-muted-foreground space-y-1">
            {result.recommended_actions.map((a, i) => <li key={i}>{a}</li>)}
          </ul>
        </div>

        <div>
          <div className="flex items-center gap-2 mb-2">
            <Link2 className="h-4 w-4 text-muted-foreground" />
            <span className="text-sm font-medium">Evidence</span>
          </div>
          <div className="flex gap-2 flex-wrap">
            {result.evidence_refs.map((ref, i) => (
              <Badge key={i} variant="secondary" className="text-xs font-mono">{ref}</Badge>
            ))}
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function MetricCard({ icon, label, value, trend }: {
  icon: React.ReactNode; label: string; value: string; trend?: string;
}) {
  return (
    <Card>
      <CardContent className="pt-4">
        <div className="flex items-center gap-2 text-xs text-muted-foreground mb-1">
          {icon}
          {label}
        </div>
        <p className="text-xl font-bold">{value}</p>
        {trend && (
          <p className={`text-xs mt-0.5 ${trend.startsWith("+") || trend.startsWith("↑") ? "text-green-500" : trend.startsWith("-") || trend.startsWith("↓") ? "text-red-500" : "text-muted-foreground"}`}>
            {trend}
          </p>
        )}
      </CardContent>
    </Card>
  );
}
