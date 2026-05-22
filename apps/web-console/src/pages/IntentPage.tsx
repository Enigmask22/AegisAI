import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { apiPost, getAuthDisplay } from "@/lib/api";
import { Brain, Loader2, Target, Route } from "lucide-react";

interface IntentResponse {
  intent: string;
  score: number;
  route_target: string;
}

const INTENT_COLORS: Record<string, string> = {
  product_question: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200",
  contract_issue: "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200",
  support_escalation: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
  sales_follow_up: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
};

export default function IntentPage() {
  const [text, setText] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<IntentResponse | null>(null);
  const [error, setError] = useState("");

  async function classify() {
    if (!text.trim()) return;
    setLoading(true);
    setError("");
    try {
      const res = await apiPost<{ text: string }, IntentResponse>("/intent/classify", { text: text.trim() });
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
            <Brain className="h-5 w-5" />
            Intent Classification
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3">
            <Badge variant="outline">{getAuthDisplay()}</Badge>
          </div>
          <Textarea
            placeholder="Enter text to classify (e.g., 'Need contract clause review before renewal')"
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="min-h-[80px]"
          />
          <Button onClick={classify} disabled={loading || !text.trim()} className="w-full">
            {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
            Classify Intent
          </Button>
          {error && <p className="text-sm text-destructive">{error}</p>}
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardContent className="pt-6 space-y-4">
            <div className="flex items-center gap-3">
              <span className="text-sm font-medium text-muted-foreground">Detected:</span>
              <Badge className={INTENT_COLORS[result.intent] || ""}>{result.intent}</Badge>
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="flex items-center gap-2">
                <Target className="h-4 w-4 text-muted-foreground" />
                <div>
                  <p className="text-xs text-muted-foreground">Score</p>
                  <p className="text-2xl font-bold">{(result.score * 100).toFixed(0)}%</p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Route className="h-4 w-4 text-muted-foreground" />
                <div>
                  <p className="text-xs text-muted-foreground">Route Target</p>
                  <p className="text-sm font-mono">{result.route_target}</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
