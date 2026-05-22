import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { getAuthDisplay } from "@/lib/api";
import SettingsDialog from "@/components/SettingsDialog";
import ChatPage from "@/pages/ChatPage";
import IntentPage from "@/pages/IntentPage";
import VlmPage from "@/pages/VlmPage";
import InsightsPage from "@/pages/InsightsPage";
import DashboardPage from "@/pages/DashboardPage";
import DocumentsPage from "@/pages/DocumentsPage";
import {
  MessageSquare,
  Brain,
  FileScan,
  TrendingUp,
  Activity,
  Settings,
  Shield,
  Database,
} from "lucide-react";

type Tab = "dashboard" | "chat" | "intent" | "vlm" | "insights" | "documents";
type TargetTab = "chat" | "vlm" | "insights";

const tabs: { id: Tab; label: string; icon: React.ReactNode }[] = [
  { id: "dashboard", label: "Dashboard", icon: <Activity className="h-4 w-4" /> },
  { id: "chat", label: "Chat", icon: <MessageSquare className="h-4 w-4" /> },
  { id: "intent", label: "Intent", icon: <Brain className="h-4 w-4" /> },
  { id: "vlm", label: "VLM", icon: <FileScan className="h-4 w-4" /> },
  { id: "insights", label: "Insights", icon: <TrendingUp className="h-4 w-4" /> },
  { id: "documents", label: "Documents", icon: <Database className="h-4 w-4" /> },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<Tab>("dashboard");
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [authKey, setAuthKey] = useState(0);

  // Cross-tab navigation context from Intent → target tab
  const [pendingQuery, setPendingQuery] = useState<string>("");
  const [navigatedFromIntent, setNavigatedFromIntent] = useState(false);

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
        <div className="p-4 flex items-center gap-2">
          <Shield className="h-6 w-6 text-primary" />
          <div>
            <h1 className="text-sm font-bold leading-tight">AegisAI</h1>
            <p className="text-[10px] text-sidebar-foreground/60">Enterprise Copilot</p>
          </div>
        </div>
        <Separator className="bg-sidebar-accent" />
        <nav className="flex-1 p-2 space-y-1">
          {tabs.map((tab) => (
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
        <div className="p-3 space-y-2">
          <Badge variant="secondary" className="w-full justify-start text-[10px] truncate bg-sidebar-accent text-sidebar-foreground/80 border-sidebar-accent">
            {getAuthDisplay()}
          </Badge>
          <Button
            variant="ghost"
            size="sm"
            className="w-full justify-start text-sidebar-foreground/70 hover:bg-sidebar-accent hover:text-sidebar-foreground text-xs"
            onClick={() => setSettingsOpen(true)}
          >
            <Settings className="h-3 w-3 mr-2" />
            Settings
          </Button>
        </div>
      </aside>

      {/* Main content */}
      <main key={authKey} className="flex-1 overflow-auto p-6">
        {activeTab === "dashboard" && <DashboardPage />}
        {activeTab === "chat" && (
          <ChatPage
            prefillQuery={navigatedFromIntent ? pendingQuery : undefined}
            onPrefillConsumed={clearPendingQuery}
          />
        )}
        {activeTab === "intent" && (
          <IntentPage onNavigate={handleIntentNavigate} />
        )}
        {activeTab === "vlm" && (
          <VlmPage
            prefillQuestion={navigatedFromIntent ? pendingQuery : undefined}
            onPrefillConsumed={clearPendingQuery}
          />
        )}
        {activeTab === "insights" && (
          <InsightsPage
            prefillNotes={navigatedFromIntent ? pendingQuery : undefined}
            onPrefillConsumed={clearPendingQuery}
          />
        )}
        {activeTab === "documents" && <DocumentsPage />}
      </main>

      <SettingsDialog
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        onSaved={() => setAuthKey((k) => k + 1)}
      />
    </div>
  );
}
