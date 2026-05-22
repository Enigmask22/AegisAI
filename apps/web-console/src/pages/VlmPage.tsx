import { useState, useRef, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { getAuthHeaders, getAuthDisplay, API_BASE } from "@/lib/api";
import { FileScan, Loader2, MapPin, BarChart3, Upload, FileText } from "lucide-react";

function ExtractedTextPreview({ text }: { text: string }) {
  const [expanded, setExpanded] = useState(false);
  const previewLen = 600;
  const isLong = text.length > previewLen;

  return (
    <div>
      <div className="flex items-center justify-between mb-1">
        <p className="text-xs text-muted-foreground">
          Extracted Text ({text.length.toLocaleString()} chars)
        </p>
        {isLong && (
          <button
            onClick={() => setExpanded(!expanded)}
            className="text-xs text-primary hover:underline"
          >
            {expanded ? "Collapse ▲" : "Expand ▼"}
          </button>
        )}
      </div>
      <p className="text-sm bg-muted p-3 rounded-md max-h-48 overflow-y-auto whitespace-pre-wrap">
        {isLong && !expanded ? text.slice(0, previewLen) + "..." : text}
      </p>
    </div>
  );
}

interface VlmResponse {
  extracted_text: string;
  answer: string;
  bbox_refs: string[] | null;
  confidence: number;
}

interface Props {
  prefillQuestion?: string;
  onPrefillConsumed?: () => void;
}

export default function VlmPage({ prefillQuestion, onPrefillConsumed }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [question, setQuestion] = useState(prefillQuestion || "");

  useEffect(() => {
    if (prefillQuestion && onPrefillConsumed) {
      setQuestion(prefillQuestion);
      onPrefillConsumed();
    }
  }, [prefillQuestion]);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<VlmResponse | null>(null);
  const [error, setError] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  function handleFileChange(e: React.ChangeEvent<HTMLInputElement>) {
    const f = e.target.files?.[0];
    if (f) setFile(f);
  }

  async function analyze() {
    if (!file || !question.trim()) return;
    setLoading(true);
    setError("");

    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("question", question.trim());

      const res = await fetch(`${API_BASE}/vlm/analyze`, {
        method: "POST",
        headers: { ...getAuthHeaders() },
        body: formData,
      });

      if (!res.ok) {
        const errText = await res.text();
        throw new Error(`API ${res.status}: ${errText}`);
      }

      const data: VlmResponse = await res.json();
      setResult(data);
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
            <FileScan className="h-5 w-5" />
            VLM Document Analysis
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3">
            <Badge variant="outline">{getAuthDisplay()}</Badge>
          </div>

          <div>
            <label className="text-sm font-medium">Document</label>
            <input
              ref={fileRef}
              type="file"
              accept=".pdf,.txt,.md,.json,.csv,.png,.jpg,.jpeg"
              onChange={handleFileChange}
              className="hidden"
            />
            <div
              onClick={() => fileRef.current?.click()}
              className="mt-1 border-2 border-dashed rounded-lg p-6 text-center cursor-pointer hover:border-primary/50 transition-colors"
            >
              {file ? (
                <div className="flex items-center gap-2 justify-center">
                  <FileText className="h-4 w-4 text-muted-foreground" />
                  <span className="text-sm">{file.name}</span>
                  <span className="text-xs text-muted-foreground">({(file.size / 1024).toFixed(1)} KB)</span>
                </div>
              ) : (
                <div className="text-sm text-muted-foreground">
                  <Upload className="h-5 w-5 mx-auto mb-1" />
                  Click to upload document (PDF, image, text)
                </div>
              )}
            </div>
          </div>

          <div>
            <label className="text-sm font-medium">Question about this document</label>
            <Textarea
              placeholder="e.g., Điều khoản gia hạn thế nào? Tài liệu này đề cập đến những rủi ro gì?"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className="min-h-[80px]"
            />
          </div>

          <Button onClick={analyze} disabled={loading || !file || !question.trim()} className="w-full">
            {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
            {loading ? "LLM analyzing document..." : "Analyze Document"}
          </Button>
          {error && <p className="text-sm text-destructive">{error}</p>}
        </CardContent>
      </Card>

      {loading && (
        <Card>
          <CardContent className="py-6 text-center text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin inline mr-2" />
            Extracting text from document + LLM analysis... (may take 10-30s)
          </CardContent>
        </Card>
      )}

      {result && (
        <Card>
          <CardContent className="pt-6 space-y-4">
            <ExtractedTextPreview text={result.extracted_text} />
            <div>
              <p className="text-xs text-muted-foreground mb-1">LLM Answer</p>
              <p className="text-sm leading-relaxed whitespace-pre-wrap">{result.answer}</p>
            </div>
            <div className="flex gap-2 flex-wrap">
              <Badge variant="default" className="flex items-center gap-1">
                <BarChart3 className="h-3 w-3" /> Confidence: {(result.confidence * 100).toFixed(0)}%
              </Badge>
              {result.bbox_refs?.map((b, i) => (
                <Badge key={i} variant="outline" className="flex items-center gap-1">
                  <MapPin className="h-3 w-3" /> {b}
                </Badge>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
