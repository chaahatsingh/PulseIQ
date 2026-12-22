import { Bar, BarChart, CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { SentimentTrend } from "../api/types";
import { formatBucketDay } from "../lib/dates";
import { formatScore } from "../lib/sentiment";

const BAND_PADDING = 40;

// Two stacked charts sharing an x-axis rather than one dual-axis chart: score and volume have different scales.
export default function TrendCharts({ trend }: { trend: SentimentTrend }) {
  const rows = trend.buckets.map((bucket) => ({
    day: formatBucketDay(bucket.start),
    score: bucket.average_score,
    posts: bucket.total_content,
  }));
  const axis = { stroke: "var(--muted)", fontSize: 12, tickLine: false, axisLine: false } as const;
  const tooltip = { contentStyle: { background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 8 }, cursor: { stroke: "var(--border)" } };

  return (
    <div>
      <h4>Average sentiment <span className="muted">(UTC days)</span></h4>
      <ResponsiveContainer width="100%" height={200}>
        <LineChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="var(--border)" vertical={false} />
          <XAxis dataKey="day" scale="point" padding={{ left: BAND_PADDING, right: BAND_PADDING }} {...axis} />
          <YAxis domain={[-1, 1]} ticks={[-1, -0.5, 0, 0.5, 1]} width={36} {...axis} />
          <ReferenceLine y={0} stroke="var(--muted)" strokeDasharray="3 3" />
          <Tooltip {...tooltip} formatter={(value) => [formatScore(typeof value === "number" ? value : null), "Score"]} />
          <Line dataKey="score" stroke="var(--accent)" strokeWidth={2} dot={{ r: 4, fill: "var(--accent)", stroke: "var(--surface)", strokeWidth: 2 }} connectNulls={false} />
        </LineChart>
      </ResponsiveContainer>
      <h4>Posts per day</h4>
      <ResponsiveContainer width="100%" height={130}>
        <BarChart data={rows} margin={{ top: 8, right: 12, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="var(--border)" vertical={false} />
          <XAxis dataKey="day" scale="point" padding={{ left: BAND_PADDING, right: BAND_PADDING }} {...axis} />
          <YAxis width={36} allowDecimals={false} {...axis} />
          <Tooltip {...tooltip} cursor={{ fill: "var(--border)", opacity: 0.4 }} formatter={(value) => [Number(value).toLocaleString(), "Posts"]} />
          <Bar dataKey="posts" fill="var(--accent)" radius={[4, 4, 0, 0]} maxBarSize={36} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
