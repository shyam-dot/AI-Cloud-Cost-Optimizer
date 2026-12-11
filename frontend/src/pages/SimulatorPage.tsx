import { useQuery } from "@tanstack/react-query";
import { PiggyBank, TrendingDown, Wallet, Wrench } from "lucide-react";
import { useEffect, useState } from "react";

import { ApiErrorNotice } from "@/components/ApiErrorNotice";
import { SimulationComparisonChart } from "@/components/charts/SimulationComparisonChart";
import { StatCard } from "@/components/StatCard";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Slider } from "@/components/ui/slider";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { fetchScenarios, getApiErrorMessage, runSimulation } from "@/lib/api";
import { formatCurrency, formatNumber } from "@/lib/format";

// The shadcn/base-ui Slider wrapper types its value as number | readonly
// number[] regardless of the concrete single-thumb value passed in.
function toSliderNumber(value: number | readonly number[]): number {
  return Array.isArray(value) ? value[0] : (value as number);
}

export function SimulatorPage() {
  const scenariosQuery = useQuery({
    queryKey: ["scenarios"],
    queryFn: fetchScenarios,
  });

  const [scenarioId, setScenarioId] = useState<string | null>(null);
  const [draftParams, setDraftParams] = useState<Record<string, number>>({});
  const [committedParams, setCommittedParams] = useState<Record<string, number>>({});

  const scenarios = scenariosQuery.data ?? [];
  const activeScenario = scenarios.find((s) => s.id === scenarioId) ?? null;

  // Once scenarios load, select the first one and seed its param defaults.
  useEffect(() => {
    if (!scenarioId && scenarios.length > 0) {
      const first = scenarios[0];
      setScenarioId(first.id);
      const defaults = Object.fromEntries(first.params.map((p) => [p.name, p.default]));
      setDraftParams(defaults);
      setCommittedParams(defaults);
    }
  }, [scenarios, scenarioId]);

  const handleScenarioChange = (id: string) => {
    const next = scenarios.find((s) => s.id === id);
    if (!next) return;
    setScenarioId(id);
    const defaults = Object.fromEntries(next.params.map((p) => [p.name, p.default]));
    setDraftParams(defaults);
    setCommittedParams(defaults);
  };

  const simulationQuery = useQuery({
    queryKey: ["simulation", scenarioId, committedParams],
    queryFn: () => runSimulation(scenarioId as string, committedParams),
    enabled: !!scenarioId,
    retry: false,
  });

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">What-If Simulator</h1>
        <p className="text-sm text-muted-foreground">
          Simulate a cost-optimization scenario and see the impact on your
          total monthly bill, computed by the same rule-based engine behind
          the Recommendations page.
        </p>
      </div>

      {scenariosQuery.isError ? (
        <ApiErrorNotice
          title="Couldn't load scenarios"
          message={getApiErrorMessage(scenariosQuery.error, "Could not reach the backend API.")}
        />
      ) : scenariosQuery.isLoading || !activeScenario ? (
        <div className="flex h-40 items-center justify-center text-sm text-muted-foreground">
          Loading...
        </div>
      ) : (
        <>
          <Tabs value={scenarioId ?? undefined} onValueChange={handleScenarioChange}>
            <TabsList>
              {scenarios.map((s) => (
                <TabsTrigger key={s.id} value={s.id}>
                  {s.label}
                </TabsTrigger>
              ))}
            </TabsList>
          </Tabs>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">{activeScenario.label}</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-6">
              <p className="text-sm text-muted-foreground">{activeScenario.description}</p>

              {activeScenario.params.map((param) => (
                <div key={param.name} className="flex flex-col gap-3">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium">{param.label}</span>
                    <span className="tabular-nums text-muted-foreground">
                      {draftParams[param.name] ?? param.default}
                      {param.name === "percent" ? "%" : ""}
                    </span>
                  </div>
                  <Slider
                    min={param.min}
                    max={param.max}
                    step={1}
                    value={draftParams[param.name] ?? param.default}
                    onValueChange={(value) =>
                      setDraftParams((prev) => ({ ...prev, [param.name]: toSliderNumber(value) }))
                    }
                    onValueCommitted={(value) =>
                      setCommittedParams((prev) => ({
                        ...prev,
                        [param.name]: toSliderNumber(value),
                      }))
                    }
                  />
                </div>
              ))}

              {simulationQuery.isError ? (
                <ApiErrorNotice
                  title="Couldn't run simulation"
                  message={getApiErrorMessage(
                    simulationQuery.error,
                    "Could not reach the backend API."
                  )}
                />
              ) : simulationQuery.isLoading ? (
                <div className="flex h-32 items-center justify-center text-sm text-muted-foreground">
                  Calculating...
                </div>
              ) : simulationQuery.data ? (
                <div className="flex flex-col gap-6">
                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
                    <StatCard
                      icon={Wallet}
                      label="Current monthly cost"
                      value={formatCurrency(simulationQuery.data.current_monthly_cost)}
                    />
                    <StatCard
                      icon={TrendingDown}
                      label="Optimized monthly cost"
                      value={formatCurrency(simulationQuery.data.optimized_monthly_cost)}
                    />
                    <StatCard
                      icon={PiggyBank}
                      label="Monthly / annual savings"
                      value={`${formatCurrency(simulationQuery.data.monthly_savings)} / ${formatCurrency(simulationQuery.data.annual_savings)}`}
                    />
                    <StatCard
                      icon={Wrench}
                      label="Resources affected"
                      value={formatNumber(simulationQuery.data.affected_resources)}
                    />
                  </div>

                  <div>
                    <div className="mb-2 flex items-baseline justify-between">
                      <span className="text-sm font-medium">Cost comparison</span>
                      <span className="text-sm text-muted-foreground">
                        {simulationQuery.data.savings_pct}% reduction in total monthly cost
                      </span>
                    </div>
                    <SimulationComparisonChart
                      currentCost={simulationQuery.data.current_monthly_cost}
                      optimizedCost={simulationQuery.data.optimized_monthly_cost}
                    />
                  </div>
                </div>
              ) : null}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
