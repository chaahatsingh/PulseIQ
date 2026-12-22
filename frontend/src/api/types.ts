// Mirrors backend/app/schemas (analytics, overview, content, sentiment). Datetimes arrive as UTC ISO strings.
export type SentimentLabel = "negative" | "neutral" | "positive";

export interface SentimentOverview {
  total_content: number;
  scored_content: number;
  counts: Record<SentimentLabel, number>;
  percentages: Record<SentimentLabel, number>;
  average_score: number | null;
}

export interface TrendBucket {
  start: string;
  total_content: number;
  scored_content: number;
  average_score: number | null;
  counts: Record<SentimentLabel, number>;
}

export interface SentimentTrend {
  scope: "topic" | "category";
  name: string;
  topic_ids: number[];
  interval: "hour" | "day";
  start: string;
  end: string;
  buckets: TrendBucket[];
}

export interface TrendingTopic {
  topic_id: number;
  topic_name: string;
  category: string;
  recent_count: number;
  baseline_average_count: number | null;
  spike_ratio: number | null;
  recent_average_score: number | null;
  baseline_average_score: number | null;
  sentiment_shift: number | null;
}

export interface TrendingResponse {
  hours: number;
  generated_at: string;
  baseline_windows_used: number;
  topics: TrendingTopic[];
}

export interface CategoryOverview {
  category: string;
  topic_count: number;
  sentiment: SentimentOverview;
}

export interface DashboardResponse {
  days: number;
  generated_at: string;
  sentiment: SentimentOverview;
  categories: CategoryOverview[];
  trending: TrendingResponse;
}

export interface TopicOverview {
  topic_id: number;
  topic_name: string;
  sentiment: SentimentOverview;
}

export interface ContentItem {
  id: number;
  source: string;
  author: string;
  text: string;
  url: string;
  published_at: string;
  topic_id: number | null;
  sentiment: { label: SentimentLabel; score: number } | null;
}

export interface ModuleOverview {
  category: string;
  days: number;
  sentiment: SentimentOverview;
  daily_trend: SentimentTrend;
  topics: TopicOverview[];
  most_positive: ContentItem[];
  most_negative: ContentItem[];
}
