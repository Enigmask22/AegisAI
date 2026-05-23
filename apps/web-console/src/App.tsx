import { useState } from "react";
import { AuthProvider, useAuth } from "@/lib/AuthContext";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import LoginPage from "@/pages/LoginPage";
import ChatPage from "@/pages/ChatPage";
import IntentPage from "@/pages/IntentPage";
import VlmPage from "@/pages/VlmPage";
import DashboardPage from "@/pages/DashboardPage";
import DocumentsPage from "@/pages/DocumentsPage";
import EnterpriseInsightsPage from "@/pages/EnterpriseInsightsPage";
import AdminTenantsPage from "@/pages/AdminTenantsPage";
import {
  MessageSquare, Brain, FileScan, TrendingUp, Activity,
  Settings, Shield, Database, LogOut, Building2, Server, Users,
} from "lucide-react";

type Tab = "dashboard" | "chat" | "intent" | "vlm" | "insights" | "documents" | "admin-tenants" | "admin-insights";

interface TabDef {
  id: Tab;
  label: string;
  icon: React.ReactNode;
  adminOnly?: boolean;
  enterpriseOnly?: boolean;
}

const allTabs: TabDef[] = [
  { id: "dashboard", label: "Dashboard", icon: <Activity className="h-4 w-4" /> },
  { id: "chat", label: "Chat", icon: <MessageSquare className="h-4 w-4" />, enterpriseOnly: true },
  { id: "intent", label: "Intent", icon: <Brain className="h-4 w-4" />, enterpriseOnly: true },
  { id: "vlm", label: "VLM", icon: <FileScan className="h-4 w-4" />, enterpriseOnly: true },
  { id: "insights", label: "Business", icon: <TrendingUp className="h-4 w-4" />, enterpriseOnly: true },
  { id: "documents", label: "Documents", icon: <Database className="h-4 w-4" /> },
  { id: "admin-tenants", label: "Tenants", icon: <Users className="h-4 w-4" />, adminOnly: true },
];

type TargetTab = "chat" | "vlm" | "insights";

function AppShell() {
  const { auth, isLoggedIn, logout } = useAuth();
  const [activeTab, setActiveTab] = useState<Tab>("dashboard");
  const [pendingQuery, setPendingQuery] = useState("");
  const [navigatedFromIntent, setNavigatedFromIntent] = useState(false);

  if (!isLoggedIn || !auth) {
    return <LoginPage />;
  }

  const isAdmin = auth.portalMode === "admin";
  const visibleTabs = allTabs.filter(
    (t) => !t.adminOnly || isAdmin && !t.enterpriseOnly || !isAdmin
  ).filter(t => {
    if (t.adminOnly && !isAdmin) return false;
    if (t.enterpriseOnly && isAdmin) return false;
    return true;
  });

  function handleIntentNavigate(tab: TargetTab, query: string) {
    setPendingQuery(query);
    setNavigatedFromIntent(true);
    setActiveTab(tab as Tab);
  }

  function clearPendingQuery() {
    setPendingQuery("");
    setNavigatedFromIntent(false);
  }

  return (
    <div className="flex h-screen bg-background">
      {/* Sidebar */}
      <aside className="w-56 border-r bg-sidebar text-sidebar-foreground flex flex-col">
        {/* Brand */}
        <div className="p-4 flex items-center gap-2">
          <Shield className="h-6 w-6 text-primary" />
          <div>
            <h1 className="text-sm font-bold leading-tight">AegisAI</h1>
            <p className="text-[10px] text-sidebar-foreground/60">
              {isAdmin ? "Admin Console" : "Enterprise Copilot"}
            </p>
          </div>
        </div>
        <Separator className="bg-sidebar-accent" />

        {/* Portal indicator */}
        <div className="px-3 pt-2">
          <Badge
            variant="secondary"
            className={`w-full justify-center text-[10px] gap-1 ${
              isAdmin
                ? "bg-emerald-900/40 text-emerald-300 border-emerald-800"
                : "bg-blue-900/40 text-blue-300 border-blue-800"
            }`}
          >
            {isAdmin ? <Server className="h-3 w-3" /> : <Building2 className="h-3 w-3" />}
            {isAdmin ? "Admin" : auth.tenantName}
          </Badge>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-2 space-y-1 mt-2">
          {visibleTabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`w-full flex items-center gap-3 px-3 py-2 text-sm rounded-md transition-colors cursor-pointer ${
                activeTab === tab.id
                  ? "bg-sidebar-accent text-sidebar-foreground font-medium"
                  : "text-sidebar-foreground/70 hover:bg-sidebar-accent/50 hover:text-sidebar-foreground"
              }`}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </nav>

        <Separator className="bg-sidebar-accent" />

        {/* User info + Logout */}
        <div className="p-3 space-y-2">
          <div className="text-[10px] text-sidebar-foreground/50 px-1 space-y-0.5">
            <div className="flex items-center gap-1">
              <span className="opacity-50">Role:</span>
              <span className="font-medium text-sidebar-foreground/80">{auth.role}</span>
            </div>
            <div className="flex items-center gap-1">
              <span className="opacity-50">Tenant:</span>
              <span className="font-medium text-sidebar-foreground/80 truncate">{auth.tenantName}</span>
            </div>
          </div>
          <Button
            variant="ghost"
            size="sm"
            className="w-full justify-start text-sidebar-foreground/60 hover:bg-sidebar-accent hover:text-sidebar-foreground text-xs"
            onClick={logout}
          >
            <LogOut className="h-3 w-3 mr-2" />
            Sign Out
          </Button>
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto p-6">
        {activeTab === "dashboard" && <DashboardPage />}
        {activeTab === "chat" && (
          <ChatPage
            prefillQuery={navigatedFromIntent ? pendingQuery : undefined}
            onPrefillConsumed={clearPendingQuery}
          />
        )}
        {activeTab === "intent" && <IntentPage onNavigate={handleIntentNavigate} />}
        {activeTab === "vlm" && (
          <VlmPage
            prefillQuestion={navigatedFromIntent ? pendingQuery : undefined}
            onPrefillConsumed={clearPendingQuery}
          />
        )}
        {activeTab === "insights" && <EnterpriseInsightsPage />}
        {activeTab === "documents" && <DocumentsPage />}
        {activeTab === "admin-tenants" && <AdminTenantsPage />}
      </main>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  );
}
