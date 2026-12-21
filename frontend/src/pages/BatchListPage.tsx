import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { BatchSummary, IMAGE_SOURCE_LABELS, PROMO_LABELS, fetchBatches } from "../api";
import StatusBadge from "../components/StatusBadge";
import UsageText from "../components/UsageText";

export default function BatchListPage() {
  const [batches, setBatches] = useState<BatchSummary[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    fetchBatches()
      .then(setBatches)
      .catch((err: Error) => setError(err.message));
  }, []);

  return (
    <section>
      <header className="page-head">
        <div>
          <p className="eyebrow">WORKSHOP</p>
          <h1>批次工坊</h1>
        </div>
        <Link className="primary-btn" to="/batches/new">
          创建批次
        </Link>
      </header>
      {error ? <p className="error-text">{error}</p> : null}
      {batches.length === 0 && !error ? (
        <div className="empty-card">还没有批次。先选宣传类型，提交第一条需求。</div>
      ) : (
        <div className="card-grid">
          {batches.map((batch) => (
            <Link key={batch.id} className="batch-card" to={`/batches/${batch.id}`}>
              <div className="batch-card-top">
                <span>{PROMO_LABELS[batch.promo_type] || batch.promo_type}</span>
                <StatusBadge status={batch.status} />
              </div>
              <h2>{batch.subject_name}</h2>
              <p>
                {batch.requested_count} 条 · {batch.created_at?.replace("T", " ").slice(0, 16)}
              </p>
              <p className="muted">{IMAGE_SOURCE_LABELS[batch.image_source || "generate"] || "生成配图"}</p>
              <UsageText usage={batch.usage} />
            </Link>
          ))}
        </div>
      )}
    </section>
  );
}
