import { useEffect, useState } from "react";
import { BatchSummary, IMAGE_SOURCE_LABELS, PROMO_LABELS, exportBatchUrl, fetchBatches } from "../api";
import StatusBadge from "../components/StatusBadge";
import UsageText from "../components/UsageText";

type HistoryBatch = Pick<BatchSummary, "id" | "promo_type" | "subject_name" | "status"> &
  Partial<BatchSummary>;

function HistoryView({ batches }: { batches: HistoryBatch[] }) {
  return (
    <section>
      <header className="page-head">
        <div>
          <p className="eyebrow">ARCHIVE</p>
          <h1>历史库</h1>
        </div>
      </header>
      {batches.length === 0 ? (
        <div className="empty-card">还没有历史批次。</div>
      ) : (
        <div className="card-grid">
          {batches.map((batch) => (
            <article key={batch.id} className="batch-card">
              <div className="batch-card-top">
                <span>{PROMO_LABELS[batch.promo_type] || batch.promo_type}</span>
                <StatusBadge status={batch.status} />
              </div>
              <h2>{batch.subject_name}</h2>
              <p className="muted">{batch.created_at?.replace("T", " ").slice(0, 16)}</p>
              <p className="muted">{IMAGE_SOURCE_LABELS[batch.image_source || "generate"] || "生成配图"}</p>
              <UsageText usage={batch.usage} />
              <div className="row-between">
                <a className="primary-btn" href={`/batches/${batch.id}`}>
                  打开批次
                </a>
                {batch.status === "approved" || batch.status === "partial_approved" ? (
                  <a className="ghost-btn" href={exportBatchUrl(batch.id)}>
                    再次导出
                  </a>
                ) : null}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}

export default function HistoryPage({ batches }: { batches?: HistoryBatch[] }) {
  const [remote, setRemote] = useState<BatchSummary[]>([]);
  const [error, setError] = useState("");

  useEffect(() => {
    if (batches) return;
    fetchBatches()
      .then(setRemote)
      .catch((err: Error) => setError(err.message));
  }, [batches]);

  if (batches) return <HistoryView batches={batches} />;
  if (error) return <p className="error-text">{error}</p>;
  return <HistoryView batches={remote} />;
}
