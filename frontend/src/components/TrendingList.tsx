import { Link } from "react-router-dom";
import type { TrendingResponse } from "../api/types";
import { formatScore, scoreColor } from "../lib/sentiment";

export default function TrendingList({ trending }: { trending: TrendingResponse }) {
  // Without a baseline there's nothing to compare against, so a ranking by volume would be misleading as "trending".
  if (trending.baseline_windows_used === 0) {
    return <p className="state">Not enough history yet to detect spikes. Trends appear after about two days of collection.</p>;
  }
  if (trending.topics.length === 0) return <p className="state">No topics are spiking right now.</p>;
  return (
    <ol className="trending">
      {trending.topics.map((topic) => (
        <li key={topic.topic_id}>
          <div>
            <Link to={`/topics/${topic.topic_id}`}><strong>{topic.topic_name}</strong></Link>
            <span className="muted"> · {topic.category}</span>
          </div>
          <div className="trending-stats">
            <span className="spike">{topic.spike_ratio?.toFixed(1)}× usual</span>
            <span className="muted">{topic.recent_count} posts / {trending.hours}h</span>
            <span style={{ color: scoreColor(topic.recent_average_score) }}>{formatScore(topic.recent_average_score)}</span>
          </div>
        </li>
      ))}
    </ol>
  );
}
