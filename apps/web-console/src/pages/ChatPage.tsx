import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { apiPostStream, getAuthDisplay } from "@/lib/api";
import { MessageSquare, Send, Loader2, FileText, Wrench, Brain, ListOrdered } from "lucide-react";

interface Citation {
  source_id: string;
  quote: string;
  score: number;
}

interface StreamEvent {
  type: "citations" | "token" | "done" | "error" | "plan_steps" | "tools";
  citations?: Citation[];
  token?: string;
  confidence?: number;
  message?: string;
  plan_steps?: string[];
  tools_used?: string[];
}

interface Props {
  prefillQuery?: string;
  onPrefillConsumed?: () => void;
}

export default function ChatPage({ prefillQuery, onPrefillConsumed }: Props) {
  const [query, setQuery] = useState(prefillQuery || "");

  useEffect(() => {
    if (prefillQuery && onPrefillConsumed) {
      setQuery(prefillQuery);
      onPrefillConsumed();
    }
  }, [prefillQuery]);
  const [scope, setScope] = useState("internal");
  const [toolMode, setToolMode] = useState("auto");
  const [loading, setLoading] = useState(false);
  const [answer, setAnswer] = useState("");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [planSteps, setPlanSteps] = useState<string[]>([]);
  const [toolsUsed, setToolsUsed] = useState<string[]>([]);
  const [confidence, setConfidence] = useState<number | null>(null);
  const [error, setError] = useState("");

  async function handleSubmit() {
    if (!query.trim()) return;
    setLoading(true);
    setError("");
    setAnswer("");
    setCitations([]);
    setPlanSteps([]);
    setToolsUsed([]);
    setConfidence(null);

    try {
      const stream = await apiPostStream("/chat/query/stream", {
        user_id: "web-user",
        query: query.trim(),
        context_scope: scope,
        tool_mode: toolMode,
      });

      const reader = stream.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          try {
            const event: StreamEvent = JSON.parse(line.slice(6));
            switch (event.type) {
              case "citations":
                setCitations(event.citations || []);
                break;
              case "token":
                setAnswer((prev) => prev + (event.token || ""));
                break;
              case "done":
                setConfidence(event.confidence ?? null);
                break;
              case "error":
                setError(event.message || "Stream error");
                break;
            }
          } catch {
            // skip malformed JSON
          }
        }
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Request failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2 space-y-4">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <MessageSquare className="h-5 w-5" />
              RAG Chat
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-3">
              <Select value={scope} onChange={(e) => setScope(e.target.value)} className="w-36">
                <option value="internal">Internal</option>
                <option value="confidential">Confidential</option>
              </Select>
              <Select value={toolMode} onChange={(e) => setToolMode(e.target.value)} className="w-28">
                <option value="auto">Auto</option>
                <option value="strict">Strict</option>
                <option value="off">Off</option>
              </Select>
              <Badge variant="outline" className="text-xs">{getAuthDisplay()}</Badge>
            </div>
            <div className="flex gap-3">
              <Textarea
                placeholder="Ask a question..."
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSubmit(); }
                }}
                className="min-h-[100px]"
              />
              <Button onClick={handleSubmit} disabled={loading || !query.trim()} size="icon" className="h-auto min-h-[100px] aspect-square">
                {loading ? <Loader2 className="h-5 w-5 animate-spin" /> : <Send className="h-5 w-5" />}
              </Button>
            </div>
            {error && <p className="text-sm text-destructive">{error}</p>}
          </CardContent>
        </Card>

        {loading && !answer && (
          <Card>
            <CardContent className="py-6 text-center text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin inline mr-2" />
              Intent classifying → RAG retrieving → LLM generating...
            </CardContent>
          </Card>
        )}

        {answer && (
          <Card>
            <CardHeader><CardTitle className="text-lg">Answer</CardTitle></CardHeader>
            <CardContent>
              <p className="text-sm leading-relaxed whitespace-pre-wrap">{answer}</p>
              <div className="flex gap-2 mt-4 flex-wrap">
                {confidence !== null && (
                  <Badge variant={confidence >= 0.6 ? "success" : "secondary"}>
                    Confidence: {(confidence * 100).toFixed(0)}%
                  </Badge>
                )}
              </div>
            </CardContent>
          </Card>
        )}
      </div>

      <div className="space-y-4">
        {/* Orchestration Panel */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <Brain className="h-4 w-4" />
              Orchestration
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {loading || answer ? (
              <>
                <div>
                  <div className="flex items-center gap-1 mb-1">
                    <ListOrdered className="h-3 w-3 text-muted-foreground" />
                    <span className="text-xs font-medium">Plan Steps</span>
                  </div>
                  <div className="space-y-1">
                    {["Intent classification", "Retrieve context", "Execute tools", "Evaluate grounding"].map((s, i) => (
                      <div key={i} className="text-xs text-muted-foreground flex items-center gap-1">
                        <span className="text-green-500">✓</span> {s}
                      </div>
                    ))}
                  </div>
                </div>
                <Separator />
                <div>
                  <div className="flex items-center gap-1 mb-1">
                    <Wrench className="h-3 w-3 text-muted-foreground" />
                    <span className="text-xs font-medium">Tools Activated</span>
                  </div>
                  <div className="flex gap-1 flex-wrap">
                    {toolMode === "off" ? (
                      <span className="text-xs text-muted-foreground">None (tool_mode=off)</span>
                    ) : (
                      <>
                        <Badge variant="outline" className="text-xs">kb_search</Badge>
                        <Badge variant="outline" className="text-xs">policy_check</Badge>
                      </>
                    )}
                  </div>
                </div>
              </>
            ) : (
              <p className="text-sm text-muted-foreground">Submit a query to see orchestration steps.</p>
            )}
          </CardContent>
        </Card>

        {/* Citations Panel */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-lg">
              <FileText className="h-4 w-4" />
              Citations
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {citations.length > 0 ? (
              citations.map((c, i) => (
                <div key={i} className="space-y-1">
                  <div className="flex items-center justify-between">
                    <Badge variant="secondary" className="text-xs">{c.source_id}</Badge>
                    <span className="text-xs text-muted-foreground">{(c.score * 100).toFixed(0)}%</span>
                  </div>
                  <p className="text-xs text-muted-foreground line-clamp-3">{c.quote}</p>
                  <Separator />
                </div>
              ))
            ) : (
              <p className="text-sm text-muted-foreground">
                {loading ? "Retrieving..." : "Submit a query to see citations."}
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
