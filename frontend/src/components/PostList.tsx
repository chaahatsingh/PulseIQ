import type { ContentItem } from "../api/types";
import { formatLocalDateTime } from "../lib/dates";
import { formatScore, scoreColor } from "../lib/sentiment";

export default function PostList({ title, posts }: { title: string; posts: ContentItem[] }) {
  return (
    <section className="card">
      <h3 style={{ marginTop: 0 }}>{title}</h3>
      {posts.length === 0 && <p className="state">No posts in this period.</p>}
      <ul className="posts">
        {posts.map((post) => (
          <li key={post.id}>
            <a href={post.url} target="_blank" rel="noreferrer">{post.text}</a>
            <div className="muted">
              <strong style={{ color: scoreColor(post.sentiment?.score ?? null) }}>{formatScore(post.sentiment?.score ?? null)}</strong>
              {" · "}{post.author} · {post.source} · {formatLocalDateTime(post.published_at)}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
