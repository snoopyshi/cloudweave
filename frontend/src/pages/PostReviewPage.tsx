import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { Post, approvePost, downloadPostUrl, fetchPost, redoPost } from "../api";
import PostPreview from "../components/PostPreview";
import StatusBadge from "../components/StatusBadge";

type PostLike = Pick<Post, "id" | "title" | "body" | "tags" | "status" | "images"> &
  Partial<Post>;

async function copyText(value: string) {
  await navigator.clipboard.writeText(value);
}

function downloadText(filename: string, value: string) {
  const blob = new Blob([value], { type: "text/plain;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function PostReviewView({ post, onReload }: { post: PostLike; onReload?: () => void }) {
  const [redoOpen, setRedoOpen] = useState(false);
  const [error, setError] = useState("");
  const pending = post.status === "pending_review";
  const failed = post.status === "failed";
  const approved = post.status === "approved";
  const tagsText = (post.tags || []).map((tag) => `#${tag}`).join(" ");

  async function handleApprove() {
    try {
      await approvePost(post.id);
      onReload?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "通过失败");
    }
  }

  async function handleRedo(mode: "copy" | "images" | "all") {
    try {
      await redoPost(post.id, mode);
      setRedoOpen(false);
      onReload?.();
    } catch (err) {
      setError(err instanceof Error ? err.message : "重做失败");
    }
  }

  return (
    <section>
      <header className="page-head">
        <div>
          <p className="eyebrow">REVIEW</p>
          <h1>{post.title || "待生成标题"}</h1>
        </div>
        <StatusBadge status={post.status} />
      </header>
      {post.error_message ? <p className="error-text">{post.error_message}</p> : null}
      {error ? <p className="error-text">{error}</p> : null}
      <PostPreview post={post} />
      <div className="row-between" style={{ marginTop: 18 }}>
        <div className="row-between">
          {pending ? (
            <button className="primary-btn" type="button" onClick={handleApprove}>
              通过
            </button>
          ) : null}
          {pending || failed ? (
            <button className="danger-btn" type="button" onClick={() => setRedoOpen(true)}>
              重做
            </button>
          ) : null}
        </div>
        {approved ? (
          <div className="row-between">
            <button className="ghost-btn" type="button" onClick={() => copyText(post.title)}>
              复制标题
            </button>
            <button className="ghost-btn" type="button" onClick={() => downloadText("title.txt", post.title)}>
              下载标题
            </button>
            <button className="ghost-btn" type="button" onClick={() => copyText(post.body)}>
              复制正文
            </button>
            <button className="ghost-btn" type="button" onClick={() => downloadText("body.txt", post.body)}>
              下载正文
            </button>
            <button className="ghost-btn" type="button" onClick={() => copyText(tagsText)}>
              复制标签
            </button>
            <button className="ghost-btn" type="button" onClick={() => downloadText("tags.txt", tagsText)}>
              下载标签
            </button>
            <a className="primary-btn" href={downloadPostUrl(post.id)}>
              下载本条
            </a>
          </div>
        ) : null}
      </div>
      {approved
        ? (post.images || []).map((image) => (
            <a key={image.id} className="ghost-btn" href={image.url} download style={{ marginRight: 8 }}>
              下载{image.kind === "cover" ? "封面" : `卡片${image.sort_order}`}
            </a>
          ))
        : null}
      {post.revisions && post.revisions.length > 0 ? (
        <div className="panel" style={{ marginTop: 18 }}>
          <h3>重做前的旧稿</h3>
          {post.revisions.map((revision) => (
            <article key={revision.id} style={{ marginTop: 12 }}>
              <strong>{revision.title}</strong>
              <p className="muted">{revision.body}</p>
            </article>
          ))}
        </div>
      ) : null}
      {redoOpen ? (
        <div className="modal-backdrop">
          <div className="modal">
            <h3>选择重做范围</h3>
            <button className="ghost-btn" type="button" onClick={() => handleRedo("copy")}>
              只重做文案
            </button>
            <button className="ghost-btn" type="button" onClick={() => handleRedo("images")}>
              只重做配图
            </button>
            <button className="ghost-btn" type="button" onClick={() => handleRedo("all")}>
              整条重做
            </button>
            <button className="danger-btn" type="button" onClick={() => setRedoOpen(false)}>
              取消
            </button>
          </div>
        </div>
      ) : null}
    </section>
  );
}

function PostReviewLoader() {
  const { id } = useParams();
  const postId = Number(id);
  const [post, setPost] = useState<Post | null>(null);
  const [error, setError] = useState("");

  async function load() {
    try {
      const data = await fetchPost(postId);
      setPost(data);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "加载失败");
    }
  }

  useEffect(() => {
    let timer: number | undefined;
    let cancelled = false;

    async function poll() {
      try {
        const data = await fetchPost(postId);
        if (cancelled) return;
        setPost(data);
        setError("");
        if (data.status === "redoing" || data.status === "generating") {
          timer = window.setTimeout(poll, 2000);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "加载失败");
      }
    }

    poll();
    return () => {
      cancelled = true;
      if (timer) window.clearTimeout(timer);
    };
  }, [postId]);

  if (error) return <p className="error-text">{error}</p>;
  if (!post) return <p className="muted">正在读取帖子…</p>;
  return <PostReviewView post={post} onReload={load} />;
}

export default function PostReviewPage({ post }: { post?: PostLike }) {
  if (post) return <PostReviewView post={post} />;
  return <PostReviewLoader />;
}
