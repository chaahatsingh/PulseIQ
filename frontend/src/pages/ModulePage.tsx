import { useParams } from "react-router-dom";
import { useModule } from "../api/hooks";
import DaysSelector from "../components/DaysSelector";
import { useDays } from "../lib/useDays";
import PostList from "../components/PostList";
import SentimentGauge from "../components/SentimentGauge";
import SentimentSplit from "../components/SentimentSplit";
import TopicTable from "../components/TopicTable";
import TrendCharts from "../components/TrendCharts";

export default function ModulePage() {
  const { category = "" } = useParams();
  const [days, setDays] = useDays();
  const { data, isLoading, isError, error } = useModule(category, days);
  if (isLoading) return <p className="state">Loading…</p>;
  if (isError || !data) {
    const notFound = error instanceof Error && error.message.includes("404");
    return <p className="state error">{notFound ? `No module called "${category}".` : "Couldn't load this module."}</p>;
  }
  if (data.sentiment.total_content === 0) return <><h2>{data.category}</h2><p className="state">No posts in the last {data.days} days.</p></>;

  return (
    <>
      <div className="page-header"><h2>{data.category}</h2><DaysSelector days={days} onChange={setDays} /></div>
      <p className="muted">Last {data.days} days · {data.sentiment.total_content.toLocaleString()} posts</p>
      <section className="card hero">
        <SentimentGauge score={data.sentiment.average_score} />
        <SentimentSplit sentiment={data.sentiment} />
      </section>

      <h3>Trend</h3>
      <section className="card"><TrendCharts trend={data.daily_trend} /></section>

      <h3>Topics</h3>
      <section className="card"><TopicTable topics={data.topics} /></section>

      <div className="two-col">
        <PostList title="Most positive" posts={data.most_positive} />
        <PostList title="Most negative" posts={data.most_negative} />
      </div>
    </>
  );
}
