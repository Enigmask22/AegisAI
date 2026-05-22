import { useState, useRef } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { apiPostStream, getAuthDisplay } from "@/lib/api";
import { MessageSquare, Send, Loader2, FileText, Wrench } from "lucide-react";

interface Citation {
  source_id: string;
  quote: string;
  score: number;
}

interface StreamEvent {
  type: "citations" | "token" | "done" | "error";
  citations?: Citation[];
  token?: string;
  confidence?: number;
  message?: string;
}

export default function ChatPage() {
  const [query, setQuery] = useState("");
  const [scope, setScope] = useState("internal");
  const [toolMode, setToolMode] = useState("auto");
  const [loading, setLoading] = useState(false);
  const [answer, setAnswer] = useState("");
  const [citations, setCitations] = useState<Citation[]>([]);
  const [confidence, setConfidence] = useState<number | null>(null);
  const [error, setError] = useState("");
  const abortRef = useRef<AbortController | null>(null);

  async function handleSubmit() {
    if (!query.trim()) return;
    setLoading(true);
    setError("");
    setAnswer("");
    setCitations([]);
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
            // skip malformed JSON lines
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

        {answer && (
          <Card>
            <CardHeader><CardTitle className="text-lg">Answer</CardTitle></CardHeader>
            <CardContent>
              <p className="text-sm leading-relaxed whitespace-pre-wrap">{answer}</p>
              {confidence !== null && (
                <div className="flex gap-2 mt-4">
                  <Badge variant={confidence >= 0.6 ? "success" : "secondary"}>
                    Confidence: {(confidence * 100).toFixed(0)}%
                  </Badge>
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {loading && !answer && (
          <Card>
            <CardContent className="py-6 text-center text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin inline mr-2" />
              Generating response... (CPU inference may take 1-3 minutes)
            </CardContent>
          </Card>
        )}
      </div>

      <div className="space-y-4">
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
                {loading ? "Waiting..." : "Submit a query to see citations."}
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
