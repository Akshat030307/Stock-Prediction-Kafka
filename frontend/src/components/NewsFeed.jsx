import React from "react";
import { ExternalLink } from "lucide-react";

const SentimentBadge = ({ score }) => {
  if (score === undefined || score === null) return null;
  if (score > 0.1)  return <span className="badge-positive">Positive</span>;
  if (score < -0.1) return <span className="badge-negative">Negative</span>;
  return <span className="badge-neutral">Neutral</span>;
};

const relativeTime = (iso) => {
  if (!iso) return "";
  const diff = (Date.now() - new Date(iso)) / 1000;
  if (diff < 60)   return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  return `${Math.floor(diff / 86400)}d ago`;
};

export default function NewsFeed({ articles = [], sentiments = [] }) {
  // Build a score lookup by URL for decorating articles
  const scoreByUrl = Object.fromEntries(
    sentiments.map(s => [s.url, s.score])
  );

  if (!articles.length) {
    return (
      <div className="card h-52 flex items-center justify-center text-gray-500 text-sm">
        Waiting for news data…
      </div>
    );
  }

  return (
    <div className="card flex flex-col gap-0">
      <h2 className="text-sm font-medium text-gray-300 mb-3">Latest News</h2>
      <ul className="divide-y divide-gray-700">
        {articles.slice(0, 8).map((article, i) => {
          const score = scoreByUrl[article.url];
          return (
            <li key={article.id ?? i} className="py-3 flex flex-col gap-1">
              <div className="flex items-start justify-between gap-2">
                <p className="text-sm text-gray-200 leading-snug line-clamp-2 flex-1">
                  {article.headline}
                </p>
                {article.url && (
                  <a
                    href={article.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-gray-600 hover:text-gray-400 mt-0.5 shrink-0"
                  >
                    <ExternalLink size={12} />
                  </a>
                )}
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                <span className="text-xs text-gray-500">{article.source}</span>
                <span className="text-gray-700">·</span>
                <span className="text-xs text-gray-600">
                  {relativeTime(article.published_at)}
                </span>
                <SentimentBadge score={score} />
              </div>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
