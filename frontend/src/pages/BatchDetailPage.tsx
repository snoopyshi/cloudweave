import { useEffect, useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import {
  BatchDetail,
  IMAGE_SOURCE_LABELS,
  PROMO_LABELS,
  exportBatchUrl,
  fetchBatch,
} from "../api";
import StatusBadge from "../components/StatusBadge";
import UsageText, { UsageSummary } from "../components/UsageText";

type BatchLike = {
  id: number;
  subject_name: string;
  status: string;
  promo_type?: string;
  requested_count?: number;
  core_message?: string;
  audience?: string;
  visual_brief?: string;
  references?: BatchDetail["references"];
  topics?: BatchDetail["topics"];
  posts?: Array<{ id: number; title: string; status: string; usage?: UsageSummary }>;
  usage?: UsageSummary;
  image_source?: string;
  error_message?: string;
};

function BatchDetailView({ batch }: { batch: BatchLike }) {
  const posts = batch.posts || [];
  const approvedCount = posts.filter((post) => post.status === "approved").length;
  const producing = batch.status === "producing" || posts.some((post) => post.status === "generating" || post.status === "redoing");
  const doneCount = posts.filter((post) => post.status !== "generating" && post.status !== "redoing").length;

  return (
    <section>
      <header className="page-head">
        <div>
          <p className="eyebrow">{PROMO_LABELS[batch.promo_type || ""] || "BATCH"}</p>
          <h1>{batch.subject_name}</h1>
        </div>
        <div className="row-between">
          <StatusBadge status={batch.status} />
          {approvedCount > 0 ? (
            <a className="primary-btn" href={exportBatchUrl(batch.id)}>
              导出已通过
            </a>
          ) : (
            <button className="primary-btn" type="button" disabled>
              导出已通过
            </button>
          )}
        </div>
      </header>

      <div className="panel">
        <h3>本批用量</h3>
        <UsageText usage={batch.usage} />
        <p className="muted">{IMAGE_SOURCE_LABELS[batch.image_source || "generate"] || "生成配图"}</p>
        {batch.error_message ? <p className="error-text">{batch.error_message}</p> : null}
      </div>

      {producing ? (
        <div className="panel" style={{ marginTop: 16 }}>
          <h2>正在生产</h2>
          <p className="muted">
            已完成 {doneCount} / {batch.requested_count || posts.length || 0} 条。页面每 2 秒刷新一次。
          </p>
        </div>
      ) : null}

      {batch.visual_brief ? (
        <div className="panel" style={{ marginTop: 16 }}>
          <h3>需求说明</h3>
          <p>{batch.core_message}</p>
          <p className="muted">目标人群：{batch.audience}</p>
          <p className="muted">视觉说明：{batch.visual_brief}</p>
          {batch.references && batch.references.length > 0 ? (
            <div className="image-strip">
              {batch.references.map((item) => (
                <img key={item.id} src={item.url} alt={item.original_name} />
              ))}
            </div>
          ) : null}
        </div>
      ) : null}

      {batch.topics && batch.topics.length > 0 ? (
        <div className="panel" style={{ marginTop: 16 }}>
          <h3>系统拆出的选题</h3>
          <ol>
            {batch.topics.map((topic) => (
              <li key={topic.id}>{topic.title}</li>
            ))}
          </ol>
        </div>
      ) : null}

      <div className="form-grid" style={{ marginTop: 16 }}>
        {posts.map((post) => (
          <article key={post.id} className="post-row">
            <div className="row-between">
              <h3>{post.title || "未命名帖子"}</h3>
              <StatusBadge status={post.status} />
            </div>
            <UsageText usage={post.usage} />
            <div className="row-between">
              {post.status === "pending_review" || post.status === "failed" ? (
                <a className="primary-btn" href={`/posts/${post.id}`}>
                  去审核
                </a>
              ) : (
                <a className="ghost-btn" href={`/posts/${post.id}`}>
                  查看
                </a>
              )}
              {post.status === "approved" ? (
                <a className="ghost-btn" href={`/api/posts/${post.id}/download`}>
                  下载
                </a>
              ) : null}
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

function BatchDetailLoader() {
  const { id } = useParams();
  const batchId = Number(id);
  const [batch, setBatch] = useState<BatchDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let timer: number | undefined;
    let cancelled = false;

    async function load() {
      try {
        const data = await fetchBatch(batchId);
        if (!cancelled) {
          setBatch(data);
          setError("");
          if (data.status === "producing") {
            timer = window.setTimeout(load, 2000);
          }
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "加载失败");
      }
    }

    load();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [batchId]);

  const content = useMemo(() => batch, [batch]);
  if (error) return <p className="error-text">{error}</p>;
  if (!content) return <p className="muted">正在读取批次…</p>;
  return <BatchDetailView batch={content} />;
}

export default function BatchDetailPage({ batch }: { batch?: BatchLike }) {
  if (batch) return <BatchDetailView batch={batch} />;
  return <BatchDetailLoader />;
}
