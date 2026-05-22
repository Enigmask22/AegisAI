import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { setAuthHeaders, getAuthDisplay } from "@/lib/api";
import { Settings, X } from "lucide-react";

interface Props {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
}

const ROLES = ["admin", "sales", "support", "legal", "ops"];
const TENANTS = ["tenant_alpha", "tenant_beta", "global"];

export default function SettingsDialog({ open, onClose, onSaved }: Props) {
  const [role, setRole] = useState("admin");
  const [tenant, setTenant] = useState("tenant_alpha");
  const [userId, setUserId] = useState("user_001");

  function save() {
    setAuthHeaders({
      "X-User-Role": role,
      "X-Tenant-Id": tenant,
      "X-User-Id": userId,
    });
    onSaved();
    onClose();
  }

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center">
      <Card className="w-[400px] max-w-[95vw]">
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle className="flex items-center gap-2">
            <Settings className="h-5 w-5" />
            Auth Settings
          </CardTitle>
          <Button variant="ghost" size="icon" onClick={onClose}><X className="h-4 w-4" /></Button>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <label className="text-sm font-medium">Role</label>
            <select
              value={role}
              onChange={(e) => setRole(e.target.value)}
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            >
              {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
            </select>
          </div>
          <div>
            <label className="text-sm font-medium">Tenant ID</label>
            <select
              value={tenant}
              onChange={(e) => setTenant(e.target.value)}
              className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
            >
              {TENANTS.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
          </div>
          <div>
            <label className="text-sm font-medium">User ID</label>
            <Input value={userId} onChange={(e) => setUserId(e.target.value)} />
          </div>
          <Button onClick={save} className="w-full">Save & Apply</Button>
        </CardContent>
      </Card>
    </div>
  );
}
