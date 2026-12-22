import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { apiGet } from "./client";
import type { ContentItem, DashboardResponse, ModuleOverview, SentimentLabel, SentimentTrend } from "./types";

export const useDashboard = (days = 7) =>
  useQuery({ queryKey: ["dashboard", days], queryFn: () => apiGet<DashboardResponse>(`/dashboard?days=${days}`) });

export const useModule = (category: string, days = 7) =>
  useQuery({
    queryKey: ["module", category, days],
    queryFn: () => apiGet<ModuleOverview>(`/modules/${encodeURIComponent(category)}?days=${days}`),
  });

export const useTopicTrend = (topicId: string, days: number) =>
  useQuery({
    queryKey: ["topic-trend", topicId, days],
    queryFn: () => apiGet<SentimentTrend>(`/analytics/topics/${topicId}/trend?days=${days}`),
  });

export const useTopicContent = (topicId: string, sentiment: SentimentLabel | "all", limit: number) =>
  useQuery({
    queryKey: ["topic-content", topicId, sentiment, limit],
    queryFn: () =>
      apiGet<ContentItem[]>(`/topics/${topicId}/content?limit=${limit}${sentiment === "all" ? "" : `&sentiment=${sentiment}`}`),
    placeholderData: keepPreviousData, // keep the old list visible while a filter change loads
  });
