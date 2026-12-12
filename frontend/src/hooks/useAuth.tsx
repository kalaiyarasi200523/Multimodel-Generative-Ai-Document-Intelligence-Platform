import React, { createContext, useContext, useEffect, useState } from "react";
import { authApi } from "../services/api";
import { User } from "../types";

interface AuthContextValue {
  user: User | null;
  token: string | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  register: (payload: { email: string; password: string; full_name: string; organization: string }) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("docusphere_token"));
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("docusphere_user");
    if (!raw) return null;
    try {
      return JSON.parse(raw) as User;
    } catch {
      return null;
    }
  });
  const [loading, setLoading] = useState<boolean>(!!localStorage.getItem("docusphere_token"));

  const logout = () => {
    localStorage.removeItem("docusphere_token");
    localStorage.removeItem("docusphere_user");
    setToken(null);
    setUser(null);
  };

  useEffect(() => {
    const onUnauthorized = () => logout();
    window.addEventListener("docusphere:unauthorized", onUnauthorized);
    return () => window.removeEventListener("docusphere:unauthorized", onUnauthorized);
  }, []);

  useEffect(() => {
    if (!token) {
      setLoading(false);
      return;
    }
    authApi
      .me()
      .then((res) => {
        setUser(res.data);
        localStorage.setItem("docusphere_user", JSON.stringify(res.data));
      })
      .catch(() => {
        logout();
      })
      .finally(() => setLoading(false));
  }, [token]);

  const login = async (email: string, password: string) => {
    const res = await authApi.login(email, password);
    const { access_token, user: userData } = res.data;
    localStorage.setItem("docusphere_token", access_token);
    localStorage.setItem("docusphere_user", JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
  };

  const register = async (payload: { email: string; password: string; full_name: string; organization: string }) => {
    const res = await authApi.register(payload);
    const { access_token, user: userData } = res.data;
    localStorage.setItem("docusphere_token", access_token);
    localStorage.setItem("docusphere_user", JSON.stringify(userData));
    setToken(access_token);
    setUser(userData);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextValue => {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
};
