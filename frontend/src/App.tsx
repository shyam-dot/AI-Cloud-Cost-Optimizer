import { Navigate, Route, Routes } from "react-router-dom";

import { AppLayout } from "@/components/layout/AppLayout";
import { AiAssistantPage } from "@/pages/AiAssistantPage";
import { AnomaliesPage } from "@/pages/AnomaliesPage";
import { CostAnalysisPage } from "@/pages/CostAnalysisPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ForecastPage } from "@/pages/ForecastPage";
import { RecommendationsPage } from "@/pages/RecommendationsPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { SimulatorPage } from "@/pages/SimulatorPage";

function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardPage />} />
        <Route path="/cost-analysis" element={<CostAnalysisPage />} />
        <Route path="/forecast" element={<ForecastPage />} />
        <Route path="/anomalies" element={<AnomaliesPage />} />
        <Route path="/recommendations" element={<RecommendationsPage />} />
        <Route path="/simulator" element={<SimulatorPage />} />
        <Route path="/ai-assistant" element={<AiAssistantPage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  );
}

export default App;
