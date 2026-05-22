import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { apiPost, getAuthDisplay } from "@/lib/api";
import { Brain, Loader2, Target, Route, ArrowRight, MessageSquare, FileScan, TrendingUp } from "lucide-react";

interface IntentResponse {
  intent: string;
  score: number;
  route_target: string;
}

type TargetTab = "chat" | "vlm" | "insights";

const INTENT_COLORS: Record<string, string> = {
  product_question: "bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200",
  contract_issue: "bg-amber-100 text-amber-800 dark:bg-amber-900 dark:text-amber-200",
  support_escalation: "bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200",
  sales_follow_up: "bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200",
};

const ROUTE_TO_TAB: Record<string, TargetTab> = {
  enterprise_assistant: "chat",
  contract_vlm_agent: "vlm",
  action_agent: "chat",
  gtm_insight_agent: "insights",
};

const ROUTE_LABELS: Record<string, string> = {
  enterprise_assistant: "Chat — hỏi đáp với RAG knowledge base",
  contract_vlm_agent: "VLM — phân tích tài liệu hợp đồng với LLM",
  action_agent: "Chat (strict mode) — tạo ticket + policy check",
  gtm_insight_agent: "Insights — phân tích tài khoản & cơ hội",
};

interface Props {
  onNavigate?: (tab: TargetTab, query: string) => void;
}

export default function IntentPage({ onNavigate }: Props) {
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

  function handleProceed() {
    if (!result || !onNavigate) return;
    const targetTab = ROUTE_TO_TAB[result.route_target] || "chat";
    onNavigate(targetTab, text.trim());
  }

  const targetTab = result ? ROUTE_TO_TAB[result.route_target] || "chat" : null;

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

            <Separator />

            {/* Action section */}
            <div className="bg-muted/50 rounded-lg p-4 space-y-3">
              <div className="flex items-center gap-2">
                {targetTab === "chat" && <MessageSquare className="h-4 w-4 text-primary" />}
                {targetTab === "vlm" && <FileScan className="h-4 w-4 text-primary" />}
                {targetTab === "insights" && <TrendingUp className="h-4 w-4 text-primary" />}
                <span className="text-sm font-medium">
                  Recommended: {ROUTE_LABELS[result.route_target] || "Chat"}
                </span>
              </div>
              <p className="text-xs text-muted-foreground">
                Hệ thống đề xuất xử lý câu hỏi này bằng <strong>{result.route_target}</strong>.
                Nhấn nút bên dưới để được chuyển đến tab phù hợp với query đã điền sẵn.
              </p>
              <Button onClick={handleProceed} className="w-full" variant="default">
                <ArrowRight className="h-4 w-4 mr-2" />
                Proceed to {targetTab === "chat" ? "Chat" : targetTab === "vlm" ? "VLM Analysis" : "Insights"}
              </Button>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
