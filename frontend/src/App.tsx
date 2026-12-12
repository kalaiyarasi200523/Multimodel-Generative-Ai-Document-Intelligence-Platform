import React, { useState } from "react";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import { DashboardLayout, NavSection } from "./layouts/DashboardLayout";
import { LoadingSpinner } from "./components/UI";
import { LoginPage } from "./pages/LoginPage";
import { OverviewPage } from "./pages/OverviewPage";
import { LibraryPage } from "./pages/LibraryPage";
import { UploadPage } from "./pages/UploadPage";
import { ChatPage } from "./pages/ChatPage";
import { AnalysisPage } from "./pages/AnalysisPage";
import { ComparePage } from "./pages/ComparePage";
import { ContractIntelligencePage } from "./pages/ContractIntelligencePage";
import { SearchPage } from "./pages/SearchPage";
import { AnalyticsPage } from "./pages/AnalyticsPage";
import { EvaluationPage } from "./pages/EvaluationPage";
import { SettingsPage } from "./pages/SettingsPage";

const AppShell: React.FC = () => {
  const { user, loading } = useAuth();
  const [activeNav, setActiveNav] = useState<NavSection>("overview");
  const [globalSearch, setGlobalSearch] = useState("");
  const [analysisDocId, setAnalysisDocId] = useState<number | null>(null);

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50">
        <LoadingSpinner label="Verifying workspace session..." />
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  const handleGlobalSearchSubmit = (q: string) => {
    setGlobalSearch(q);
    setActiveNav("search");
  };

  const handleAnalyzeDoc = (docId: number) => {
    setAnalysisDocId(docId);
    setActiveNav("analysis");
  };

  return (
    <DashboardLayout
      activeNav={activeNav}
      onNavigate={setActiveNav}
      globalSearch={globalSearch}
      onGlobalSearchSubmit={handleGlobalSearchSubmit}
    >
      {activeNav === "overview" && <OverviewPage onNavigate={setActiveNav} />}
      {activeNav === "library" && <LibraryPage onAnalyzeDoc={handleAnalyzeDoc} />}
      {activeNav === "upload" && <UploadPage />}
      {activeNav === "chat" && <ChatPage />}
      {activeNav === "analysis" && <AnalysisPage initialDocId={analysisDocId} />}
      {activeNav === "compare" && <ComparePage />}
      {activeNav === "contracts" && <ContractIntelligencePage />}
      {activeNav === "search" && <SearchPage initialQuery={globalSearch} />}
      {activeNav === "analytics" && <AnalyticsPage />}
      {activeNav === "evaluation" && <EvaluationPage />}
      {activeNav === "settings" && <SettingsPage />}
    </DashboardLayout>
  );
};

export default function App() {
  return (
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  );
}
