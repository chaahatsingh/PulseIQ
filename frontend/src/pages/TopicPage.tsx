import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { useTopicContent, useTopicTrend } from "../api/hooks";
import type { SentimentLabel } from "../api/types";
import DaysSelector from "../components/DaysSelector";
import SentimentGauge from "../components/SentimentGauge";
import SentimentSplit from "../components/SentimentSplit";
import TrendCharts from "../components/TrendCharts";
import { formatLocalDateTime } from "../lib/dates";
import { LABELS, formatScore, scoreColor } from "../lib/sentiment";
import { useDays } from "../lib/useDays";

const PAGE_SIZE = 20;

export default function TopicPage() {
  const { topicId = "" } = useParams();
  const navigate = useNavigate();
  const [days, setDays] = useDays();
  const [filter, setFilter] = useState<SentimentLabel | "all">("all");
  const [limit, setLimit] = useState(PAGE_SIZE);
  const trend = useTopicTrend(topicId, days);
  const content = useTopicContent(topicId, filter, limit);

  if (trend.isLoading) return <p className="state">Loading…</p>;
  if (trend.isError || !trend.data) {
    const notFound = trend.error instanceof Error && trend.error.message.includes("404");
    return <p className="state error">{notFound ? "Topic not found." : "Couldn't load this topic."}</p>;
  }

  // The trend endpoint has per-day counts, so the window's totals come from summing them.
  const counts = { negative: 0, neutral: 0, positive: 0 };
  let scoreSum = 0;
  for (const bucket of trend.data.buckets) {
    for (const label of LABELS) counts[label] += bucket.counts[label];
    scoreSum += (bucket.average_score ?? 0) * bucket.scored_content;
  }
  const scored = counts.negative + counts.neutral + counts.positive;
  const sentiment = {
    total_content: trend.data.buckets.reduce((sum, bucket) => sum + bucket.total_content, 0),
    scored_content: scored,
    counts,
    percentages: Object.fromEntries(LABELS.map((label) => [label, scored ? (counts[label] / scored) * 100 : 0])) as Record<SentimentLabel, number>,
    average_score: scored ? scoreSum / scored : null,
  };

  return (
    <>
      <button className="link-button" onClick={() => navigate(-1)}>← Back</button>
      <div className="page-header">
        <h2>{trend.data.name}</h2>
        <DaysSelector days={days} onChange={setDays} />
      </div>
      <p className="muted">Last {days} days · {sentiment.total_content.toLocaleString()} posts</p>

      <section className="card hero">
        <SentimentGauge score={sentiment.average_score} />
        <SentimentSplit sentiment={sentiment} />
      </section>

      <h3>Trend</h3>
      <section className="card"><TrendCharts trend={trend.data} /></section>

      <div className="page-header">
        <h3>Posts</h3>
        <div className="segmented" role="group" aria-label="Sentiment filter">
          {(["all", ...LABELS] as const).map((option) => (
            <button key={option} aria-pressed={option === filter} onClick={() => { setFilter(option); setLimit(PAGE_SIZE); }}>{option}</button>
          ))}
        </div>
      </div>
      <section className="card">
        {content.isError && <p className="state error">Couldn't load posts.</p>}
        {content.data?.length === 0 && <p className="state">No {filter === "all" ? "" : `${filter} `}posts yet.</p>}
        <ul className="posts">
          {content.data?.map((post) => (
            <li key={post.id}>
              <a href={post.url} target="_blank" rel="noreferrer">{post.text}</a>
              <div className="muted">
                <strong style={{ color: scoreColor(post.sentiment?.score ?? null) }}>{formatScore(post.sentiment?.score ?? null)}</strong>
                {" · "}{post.author} · {post.source} · {formatLocalDateTime(post.published_at)}
              </div>
            </li>
          ))}
        </ul>
        {content.data?.length === limit && <button className="link-button" onClick={() => setLimit(limit + PAGE_SIZE)}>Show more</button>}
      </section>
    </>
  );
}
