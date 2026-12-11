import axios from "axios";

export const api = axios.create({
  baseURL: "/api",
});

export interface DatasetSummary {
  total_records: number;
  total_resources: number;
  date_range_start: string | null;
  date_range_end: string | null;
  total_cost: number;
  services: string[];
  regions: string[];
}

export type Granularity = "daily" | "weekly" | "monthly";
export type BreakdownDimension =
  | "service"
  | "region"
  | "resource_type"
  | "cloud_provider"
  | "instance_type";

export interface CostTrendPoint {
  period: string;
  cost: number;
  record_count: number;
}

export interface CostBreakdownItem {
  name: string;
  cost: number;
  percentage: number;
  record_count: number;
}

export interface TopResourceItem {
  resource_id: string;
  service: string;
  region: string;
  resource_type: string;
  instance_type: string;
  total_cost: number;
  avg_cpu_utilization: number;
  avg_memory_utilization: number;
  record_count: number;
}

export interface UploadResult {
  filename: string;
  mode: "append" | "replace";
  rows_ingested: number;
  total_records_after: number;
}

export interface ForecastPoint {
  period: string;
  actual_cost: number | null;
  forecast_cost: number | null;
  lower_bound: number | null;
  upper_bound: number | null;
}

export interface ForecastMetrics {
  mae: number;
  rmse: number;
  mape: number;
  residual_std: number;
  holdout_days: number;
  training_days: number;
}

export interface ForecastResponse {
  horizon_days: number;
  points: ForecastPoint[];
  metrics: ForecastMetrics;
}

export interface AnomalyRecord {
  resource_id: string;
  timestamp: string;
  service: string;
  region: string;
  instance_type: string;
  cost: number;
  expected_cost: number;
  deviation_pct: number;
  severity: "critical" | "serious" | "warning";
  anomaly_score: number;
}

export interface AnomalyMetrics {
  contamination: number;
  total_records: number;
  anomalies_flagged: number;
}

export interface ModelMetricsResponse {
  forecast: ForecastMetrics | null;
  anomaly: AnomalyMetrics | null;
  trained_at: string | null;
}

export type RecommendationAction =
  | "stop"
  | "rightsize"
  | "downgrade_storage"
  | "downgrade_database"
  | "delete";

export interface Recommendation {
  resource_id: string;
  service: string;
  region: string;
  resource_type: string;
  current_instance_type: string;
  recommended_instance_type: string | null;
  action: RecommendationAction;
  action_label: string;
  cpu_utilization: number;
  memory_utilization: number;
  avg_daily_requests: number;
  current_monthly_cost: number;
  optimized_monthly_cost: number;
  monthly_savings: number;
  annual_savings: number;
  savings_pct: number;
  confidence: number;
  reason: string;
}

export interface OptimizationSummary {
  total_resources_analyzed: number;
  total_recommendations: number;
  total_current_monthly_cost: number;
  total_optimized_monthly_cost: number;
  total_monthly_savings: number;
  total_annual_savings: number;
  by_action: Record<string, number>;
}

export interface RecommendationsResponse {
  summary: OptimizationSummary;
  recommendations: Recommendation[];
}

export interface ScenarioParam {
  name: string;
  label: string;
  type: string;
  default: number;
  min: number;
  max: number;
}

export interface ScenarioDefinition {
  id: string;
  label: string;
  description: string;
  params: ScenarioParam[];
}

export interface SimulationResult {
  scenario: string;
  label: string;
  description: string;
  affected_resources: number;
  current_monthly_cost: number;
  optimized_monthly_cost: number;
  monthly_savings: number;
  annual_savings: number;
  savings_pct: number;
}

export function getApiErrorMessage(error: unknown, fallback = "Something went wrong."): string {
  if (axios.isAxiosError(error) && typeof error.response?.data?.detail === "string") {
    return error.response.data.detail;
  }
  return fallback;
}

export async function fetchHealth() {
  const { data } = await api.get<{ status: string; service: string }>("/health");
  return data;
}

export async function fetchDatasetSummary() {
  const { data } = await api.get<DatasetSummary>("/data/summary");
  return data;
}

export async function fetchCostTrend(granularity: Granularity) {
  const { data } = await api.get<CostTrendPoint[]>("/analytics/trend", {
    params: { granularity },
  });
  return data;
}

export async function fetchCostBreakdown(dimension: BreakdownDimension) {
  const { data } = await api.get<CostBreakdownItem[]>("/analytics/breakdown", {
    params: { dimension },
  });
  return data;
}

export async function fetchTopResources(limit = 10) {
  const { data } = await api.get<TopResourceItem[]>("/analytics/top-resources", {
    params: { limit },
  });
  return data;
}

export async function uploadUsageCsv(file: File, mode: "append" | "replace" = "append") {
  const formData = new FormData();
  formData.append("file", file);
  try {
    const { data } = await api.post<UploadResult>("/data/upload", formData, {
      params: { mode },
    });
    return data;
  } catch (err) {
    throw new Error(getApiErrorMessage(err, "Upload failed."));
  }
}

export async function fetchForecast(horizonDays = 14) {
  const { data } = await api.get<ForecastResponse>("/forecast", {
    params: { horizon_days: horizonDays },
  });
  return data;
}

export async function fetchAnomalies(limit = 50) {
  const { data } = await api.get<AnomalyRecord[]>("/anomalies", {
    params: { limit },
  });
  return data;
}

export async function fetchModelMetrics() {
  const { data } = await api.get<ModelMetricsResponse>("/models/metrics");
  return data;
}

export async function fetchRecommendations(options?: { action?: string; limit?: number }) {
  const { data } = await api.get<RecommendationsResponse>("/recommendations", {
    params: { action: options?.action, limit: options?.limit ?? 100 },
  });
  return data;
}

export async function fetchScenarios() {
  const { data } = await api.get<ScenarioDefinition[]>("/simulator/scenarios");
  return data;
}

export async function runSimulation(scenario: string, params: Record<string, number> = {}) {
  const { data } = await api.get<SimulationResult>("/simulator/run", {
    params: { scenario, ...params },
  });
  return data;
}

export interface AiStatus {
  available: boolean;
  model: string;
  base_url: string;
}

export interface ChatResponse {
  answer: string;
  model: string;
  context: Record<string, unknown>;
}

export interface ExplanationResponse {
  resource_id: string;
  explanation: string;
  model: string;
  context: Record<string, unknown>;
}

export async function fetchAiStatus() {
  const { data } = await api.get<AiStatus>("/ai/status");
  return data;
}

export async function sendChatMessage(question: string) {
  try {
    const { data } = await api.post<ChatResponse>("/ai/chat", { question });
    return data;
  } catch (err) {
    throw new Error(getApiErrorMessage(err, "Could not reach the AI assistant."));
  }
}

export async function explainRecommendation(resourceId: string) {
  try {
    const { data } = await api.post<ExplanationResponse>(`/ai/explain/${resourceId}`);
    return data;
  } catch (err) {
    throw new Error(getApiErrorMessage(err, "Could not generate an explanation."));
  }
}
