import { useQuery } from "@tanstack/react-query";
import { useMemo } from "react";
import { api, type Plan, type PlanItem } from "../api/client";
import { useFactory } from "./factory";

export function useImports() {
  const { factoryId } = useFactory();
  return useQuery({ queryKey: ["imports", factoryId], queryFn: () => api.imports(factoryId!), enabled: !!factoryId });
}

export function usePlans() {
  const { factoryId } = useFactory();
  return useQuery({ queryKey: ["plans", factoryId], queryFn: () => api.plans(factoryId!), enabled: !!factoryId });
}

/** The current plan is the factory's latest run. */
export function useCurrentPlan() {
  const plans = usePlans();
  const latest = plans.data?.[0];
  const plan = useQuery({
    queryKey: ["plan", latest?.id],
    queryFn: () => api.plan(latest!.id),
    enabled: !!latest,
    staleTime: 60_000,
  });
  return { plan: plan.data, isLoading: plans.isLoading || plan.isLoading, hasPlan: !!latest, latest };
}

export type Block = {
  block: number;
  gtc: string | null;
  gtcDescription: string | null;
  family: string | null;
  primaryDimension: string | null;
  primaryValue: number | null;
  first: number;
  last: number;
  items: PlanItem[];
};

export function blocksOf(plan: Plan | undefined): Block[] {
  if (!plan) return [];
  const map = new Map<number, Block>();
  for (const it of plan.items) {
    if (it.position == null || it.block == null) continue;
    let b = map.get(it.block);
    if (!b) {
      b = {
        block: it.block,
        gtc: it.values.gtc,
        gtcDescription: it.values.gtc_description,
        family: it.values.family,
        primaryDimension: it.values.primary_dimension,
        primaryValue: it.values.primary_sort_value,
        first: it.position,
        last: it.position,
        items: [],
      };
      map.set(it.block, b);
    }
    b.items.push(it);
    b.last = Math.max(b.last, it.position);
    b.first = Math.min(b.first, it.position);
  }
  return [...map.values()].sort((a, b) => a.block - b.block);
}

export function useBlocks(plan: Plan | undefined) {
  return useMemo(() => blocksOf(plan), [plan]);
}

export function isScheduled(plan: Plan, block: number) {
  const s = plan.schedule?.[String(block)];
  return !!(s?.start_date && s?.start_time && s?.schedule_no);
}
