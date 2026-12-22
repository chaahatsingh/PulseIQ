import DaysSelector from "../components/DaysSelector";
import { useDays } from "../lib/useDays";
import { useDashboard } from "../api/hooks";
import CategoryCard from "../components/CategoryCard";
import SentimentGauge from "../components/SentimentGauge";
import SentimentSplit from "../components/SentimentSplit";
import TrendingList from "../components/TrendingList";

export default function DashboardPage() {
  const [days, setDays] = useDays();
  const { data, isLoading, isError } = useDashboard(days);
  if (isLoading) return <p className="state">Loading…</p>;
  if (isError || !data) return <p className="state error">Couldn't load the dashboard.</p>;
  if (data.sentiment.total_content === 0) return <p className="state">No posts collected in the last {data.days} days.</p>;

  return (
    <>
      <div className="page-header"><h2>Overview</h2><DaysSelector days={days} onChange={setDays} /></div>
      <p className="muted">Last {data.days} days · {data.sentiment.total_content.toLocaleString()} posts · updated {new Date(data.generated_at).toLocaleTimeString()}</p>

      <section className="card hero">
        <SentimentGauge score={data.sentiment.average_score} />
        <SentimentSplit sentiment={data.sentiment} />
      </section>

      <h3>Modules</h3>
      <div className="grid">
        {data.categories.map((category) => <CategoryCard key={category.category} category={category} />)}
      </div>

      <h3>Trending topics <span className="muted">· last {data.trending.hours}h vs usual</span></h3>
      <section className="card"><TrendingList trending={data.trending} /></section>
    </>
  );
}
