import { Link } from "react-router-dom";
import type { TopicOverview } from "../api/types";
import { formatScore, scoreColor } from "../lib/sentiment";
import SentimentSplit from "./SentimentSplit";

export default function TopicTable({ topics }: { topics: TopicOverview[] }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr><th>Topic</th><th className="num">Posts</th><th className="num">Avg score</th><th>Split</th></tr>
        </thead>
        <tbody>
          {topics.map((topic) => (
            <tr key={topic.topic_id}>
              <td><Link to={`/topics/${topic.topic_id}`}>{topic.topic_name}</Link></td>
              <td className="num">{topic.sentiment.total_content.toLocaleString()}</td>
              <td className="num" style={{ color: scoreColor(topic.sentiment.average_score) }}>{formatScore(topic.sentiment.average_score)}</td>
              <td className="split-cell"><SentimentSplit sentiment={topic.sentiment} compact /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
