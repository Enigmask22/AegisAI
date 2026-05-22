import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { apiPost, apiGet, apiDelete, getAuthDisplay, getAuthHeaders } from "@/lib/api";
import { FilePlus, Loader2, Trash2, Database, RefreshCw, Shield, Tag, Hash, Upload, FileText } from "lucide-react";

interface DocItem {
  source_id: string;
  tenant_id: string;
  access_scope: string;
  source_version: string;
  pii_masked: boolean;
  checksum: string;
  content_preview: string;
}

export default function DocumentsPage() {
  const [docs, setDocs] = useState<DocItem[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  // Add form
  const [sourceId, setSourceId] = useState("");
  const [content, setContent] = useState("");
  const [scope, setScope] = useState("internal");
  const [version, setVersion] = useState("v1.0.0");
  const [pii, setPii] = useState(false);
  const [adding, setAdding] = useState(false);
  const [addResult, setAddResult] = useState("");
  const [uploading, setUploading] = useState(false);
  const [fileInputKey, setFileInputKey] = useState(0);

  useEffect(() => { refresh(); }, []);

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      const res = await apiGet<{ total: number; documents: DocItem[] }>("/documents");
      setDocs(res.documents);
      setTotal(res.total);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    } finally {
      setLoading(false);
    }
  }

  async function handleAdd() {
    if (!sourceId.trim() || !content.trim()) return;
    setAdding(true);
    setAddResult("");
    try {
      const res = await apiPost<Record<string, unknown>, { indexed: number; source_id: string; checksum: string }>(
        "/documents",
        { source_id: sourceId.trim(), content: content.trim(), access_scope: scope, source_version: version, pii_masked: pii }
      );
      setAddResult(`Added: ${res.source_id} (${res.indexed} chunk, checksum: ${res.checksum})`);
      setSourceId("");
      setContent("");
      refresh();
    } catch (e) {
      setAddResult(`Error: ${e instanceof Error ? e.message : "Failed"}`);
    } finally {
      setAdding(false);
    }
  }

  async function handleFileUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024) {
      setAddResult("Error: File too large. Max 5 MB.");
      return;
    }
    setUploading(true);
    setAddResult("");
    try {
      const formData = new FormData();
      formData.append("file", file);
      formData.append("access_scope", scope);
      formData.append("source_version", version);
      formData.append("pii_masked", String(pii));

      const auth = getAuthHeaders();
      const res = await fetch("/api/v1/documents/upload", {
        method: "POST",
        headers: auth,
        body: formData,
      });
      if (!res.ok) {
        const err = await res.text();
        throw new Error(`API ${res.status}: ${err}`);
      }
      const data = await res.json();
      setAddResult(`Uploaded: ${data.filename} → ${data.source_id} (${data.extracted_chars} chars, ${data.indexed} indexed)`);
      setFileInputKey((k) => k + 1);
      refresh();
    } catch (e) {
      setAddResult(`Error: ${e instanceof Error ? e.message : "Failed"}`);
    } finally {
      setUploading(false);
    }
  }

  async function handleDelete(sourceId: string) {
    try {
      await apiDelete(`/documents/${sourceId}`);
      refresh();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Delete failed");
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-semibold flex items-center gap-2">
          <Database className="h-6 w-6" />
          Knowledge Base Documents
        </h2>
        <div className="flex items-center gap-2">
          <Badge variant="outline">{getAuthDisplay()}</Badge>
          <Badge variant="secondary">{total} docs</Badge>
          <Button variant="outline" size="sm" onClick={refresh} disabled={loading}>
            <RefreshCw className="h-3 w-3 mr-1" /> Refresh
          </Button>
        </div>
      </div>

      {/* Add Document Card */}
      <Card>
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <FilePlus className="h-4 w-4" />
            Add Document
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
            <div>
              <label className="text-xs font-medium">Source ID</label>
              <Input placeholder="my-doc-001" value={sourceId} onChange={(e) => setSourceId(e.target.value)} />
            </div>
            <div>
              <label className="text-xs font-medium">Scope</label>
              <Select value={scope} onChange={(e) => setScope(e.target.value)}>
                <option value="internal">internal</option>
                <option value="confidential">confidential</option>
              </Select>
            </div>
            <div>
              <label className="text-xs font-medium">Version</label>
              <Input placeholder="v1.0.0" value={version} onChange={(e) => setVersion(e.target.value)} />
            </div>
            <div className="flex items-end">
              <label className="flex items-center gap-2 text-sm">
                <input type="checkbox" checked={pii} onChange={(e) => setPii(e.target.checked)} className="h-4 w-4" />
                PII Masked
              </label>
            </div>
          </div>
          <div>
            <label className="text-xs font-medium">Content</label>
            <Textarea
              placeholder="Paste document content here (min 10 characters)..."
              value={content}
              onChange={(e) => setContent(e.target.value)}
              className="min-h-[120px]"
            />
          </div>
          <div className="flex items-center gap-3 flex-wrap">
            <Button onClick={handleAdd} disabled={adding || !sourceId.trim() || content.trim().length < 10}>
              {adding ? <Loader2 className="h-4 w-4 animate-spin mr-2" /> : <FilePlus className="h-4 w-4 mr-2" />}
              Add to Knowledge Base
            </Button>

            <div className="flex items-center gap-1.5">
              <span className="text-xs text-muted-foreground">or</span>
              <label className={`inline-flex items-center justify-center gap-1.5 whitespace-nowrap rounded-md text-sm font-medium ring-offset-background transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50 border border-input bg-background hover:bg-accent hover:text-accent-foreground h-9 px-3 cursor-pointer ${uploading ? "opacity-50" : ""}`}>
                <input
                  key={fileInputKey}
                  type="file"
                  accept=".txt,.md,.json,.csv,.pdf"
                  onChange={handleFileUpload}
                  disabled={uploading}
                  className="hidden"
                />
                {uploading ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Upload className="h-3.5 w-3.5" />}
                Import File
              </label>
              <span className="text-[10px] text-muted-foreground">.txt .md .json .csv .pdf (max 5MB)</span>
            </div>

            {addResult && <span className="text-sm text-muted-foreground w-full">{addResult}</span>}
          </div>
        </CardContent>
      </Card>

      {/* Document List */}
      {error && <p className="text-sm text-destructive">{error}</p>}

      {docs.length === 0 && !loading ? (
        <Card>
          <CardContent className="py-8 text-center text-muted-foreground">
            <Database className="h-12 w-12 mx-auto mb-3 opacity-30" />
            <p>No documents in knowledge base.</p>
            <p className="text-sm">Add a document above or run <code className="bg-muted px-1 rounded">python -m pipelines.scheduled_jobs.nightly</code> to seed sample data.</p>
          </CardContent>
        </Card>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {docs.map((doc) => (
            <Card key={doc.source_id} className="hover:border-primary/30 transition-colors">
              <CardContent className="pt-4 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-sm font-semibold">{doc.source_id}</span>
                  <Button variant="ghost" size="icon" className="h-8 w-8 text-destructive hover:bg-destructive/10 cursor-pointer" onClick={() => handleDelete(doc.source_id)}>
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
                <p className="text-xs text-muted-foreground line-clamp-2">{doc.content_preview}</p>
                <div className="flex gap-1.5 flex-wrap">
                  <Badge variant="outline" className="text-[10px] flex items-center gap-1">
                    <Shield className="h-2.5 w-2.5" /> {doc.access_scope}
                  </Badge>
                  <Badge variant="outline" className="text-[10px] flex items-center gap-1">
                    <Tag className="h-2.5 w-2.5" /> {doc.source_version}
                  </Badge>
                  {doc.pii_masked && <Badge variant="success" className="text-[10px]">PII safe</Badge>}
                  <Badge variant="secondary" className="text-[10px] flex items-center gap-1 font-mono">
                    <Hash className="h-2.5 w-2.5" /> {doc.checksum}
                  </Badge>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
