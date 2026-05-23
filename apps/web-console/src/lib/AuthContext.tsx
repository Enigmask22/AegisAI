import { createContext, useContext, useState, useCallback, type ReactNode } from "react";
import { setAuthHeaders } from "@/lib/api";

export type UserRole = "admin" | "sales" | "support" | "legal" | "ops";
export type PortalMode = "admin" | "enterprise";

export interface AuthState {
  role: UserRole;
  tenantId: string;
  userId: string;
  portalMode: PortalMode;
  tenantName: string;
}

interface AuthContextType {
  auth: AuthState | null;
  isLoggedIn: boolean;
  login: (state: AuthState) => void;
  logout: () => void;
}

const TENANT_NAMES: Record<string, string> = {
  tenant_alpha: "Alpha Corporation",
  tenant_beta: "Beta Industries",
  global: "Global (AegisAI)",
};

export function getTenantName(tenantId: string): string {
  return TENANT_NAMES[tenantId] || tenantId;
}

const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [auth, setAuth] = useState<AuthState | null>(() => {
    const stored = localStorage.getItem("aegis-auth-state");
    if (stored) {
      try { return JSON.parse(stored); } catch { return null; }
    }
    return null;
  });

  const login = useCallback((state: AuthState) => {
    // Persist auth headers for API calls
    setAuthHeaders({
      "X-User-Role": state.role,
      "X-Tenant-Id": state.tenantId,
      "X-User-Id": state.userId,
    });
    localStorage.setItem("aegis-auth-state", JSON.stringify(state));
    setAuth(state);
  }, []);

  const logout = useCallback(() => {
    localStorage.removeItem("aegis-auth");
    localStorage.removeItem("aegis-auth-state");
    setAuth(null);
  }, []);

  return (
    <AuthContext.Provider value={{ auth, isLoggedIn: !!auth, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextType {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be inside AuthProvider");
  return ctx;
}
