import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { apiPost, getAuthDisplay } from "@/lib/api";
import { TrendingUp, Loader2, ShieldAlert, Lightbulb, ListChecks, Link2 } from "lucide-react";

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

interface Props {
  prefillNotes?: string;
  onPrefillConsumed?: () => void;
}

export default function InsightsPage({ prefillNotes, onPrefillConsumed }: Props) {
  const [accountId, setAccountId] = useState("acc_001");
  const [windowDays, setWindowDays] = useState("30");
  const [notes, setNotes] = useState("");

  useEffect(() => {
    if (prefillNotes && onPrefillConsumed) {
      setNotes(prefillNotes);
      onPrefillConsumed();
    }
  }, [prefillNotes]);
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

  return (
    <div className="max-w-2xl mx-auto space-y-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <TrendingUp className="h-5 w-5" />
            Account Insights
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3">
            <Badge variant="outline">{getAuthDisplay()}</Badge>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-sm font-medium">Account ID</label>
              <Select value={accountId} onChange={(e) => setAccountId(e.target.value)}>
                <option value="acc_001">acc_001 (Alpha)</option>
                <option value="acc_002">acc_002 (Alpha)</option>
                <option value="acc_003">acc_003 (Beta)</option>
              </Select>
            </div>
            <div>
              <label className="text-sm font-medium">Window (days)</label>
              <Input value={windowDays} onChange={(e) => setWindowDays(e.target.value)} type="number" min="1" max="365" />
            </div>
          </div>
          <Button onClick={generate} disabled={loading} className="w-full">
            {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
            Generate Insights
          </Button>
          {error && <p className="text-sm text-destructive">{error}</p>}
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardContent className="pt-6 space-y-4">
            <div className="flex items-center gap-3">
              <ShieldAlert className="h-4 w-4 text-muted-foreground" />
              <span className="text-sm font-medium">Risk Level:</span>
              <Badge className={RISK_COLORS[result.risk_level] || ""}>{result.risk_level.toUpperCase()}</Badge>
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
                <span className="text-sm font-medium">Evidence References</span>
              </div>
              <div className="flex gap-2 flex-wrap">
                {result.evidence_refs.map((ref, i) => (
                  <Badge key={i} variant="secondary" className="text-xs font-mono">{ref}</Badge>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
