import { Link } from "react-router-dom";
import type { CategoryOverview } from "../api/types";
import { formatScore, scoreColor } from "../lib/sentiment";
import SentimentSplit from "./SentimentSplit";

export default function CategoryCard({ category }: { category: CategoryOverview }) {
  const { sentiment } = category;
  return (
    <Link to={`/modules/${encodeURIComponent(category.category)}`} className="card category-card">
      <h3>{category.category}</h3>
      <div className="category-score" style={{ color: scoreColor(sentiment.average_score) }}>
        {formatScore(sentiment.average_score)}
      </div>
      <p className="muted">
        {sentiment.total_content.toLocaleString()} posts · {category.topic_count} topics
      </p>
      <SentimentSplit sentiment={sentiment} />
    </Link>
  );
}
