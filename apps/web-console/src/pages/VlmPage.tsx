import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Select } from "@/components/ui/select";
import { apiPost, getAuthDisplay } from "@/lib/api";
import { FileScan, Loader2, MapPin, BarChart3 } from "lucide-react";

interface VlmResponse {
  extracted_text: string;
  answer: string;
  bbox_refs: string[] | null;
  confidence: number;
}

export default function VlmPage() {
  const [file, setFile] = useState("contract_scan.pdf");
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<VlmResponse | null>(null);
  const [error, setError] = useState("");

  async function analyze() {
    if (!question.trim()) return;
    setLoading(true);
    setError("");
    try {
      const res = await apiPost<{ image_or_pdf: string; question: string }, VlmResponse>("/vlm/analyze", {
        image_or_pdf: file,
        question: question.trim(),
      });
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
            <Select value={file} onChange={(e) => setFile(e.target.value)}>
              <option value="contract_scan.pdf">contract_scan.pdf</option>
              <option value="invoice_scan.png">invoice_scan.png</option>
              <option value="legal_doc.pdf">legal_doc.pdf</option>
            </Select>
          </div>
          <div>
            <label className="text-sm font-medium">Question</label>
            <Textarea
              placeholder="e.g., Điều khoản gia hạn thế nào?"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              className="min-h-[80px]"
            />
          </div>
          <Button onClick={analyze} disabled={loading || !question.trim()} className="w-full">
            {loading ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : null}
            Analyze Document
          </Button>
          {error && <p className="text-sm text-destructive">{error}</p>}
        </CardContent>
      </Card>

      {result && (
        <Card>
          <CardContent className="pt-6 space-y-4">
            <div>
              <p className="text-xs text-muted-foreground mb-1">Extracted Text</p>
              <p className="text-sm bg-muted p-3 rounded-md">{result.extracted_text}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground mb-1">Answer</p>
              <p className="text-sm leading-relaxed">{result.answer}</p>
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
