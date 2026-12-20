import { Post } from "../api";

export default function PostPreview({ post }: { post: Pick<Post, "title" | "body" | "tags" | "images"> }) {
  const images = [...(post.images || [])].sort((a, b) => a.sort_order - b.sort_order);
  return (
    <div className="panel form-grid">
      <div>
        <p className="eyebrow">TITLE</p>
        <h2>{post.title}</h2>
      </div>
      <div>
        <p className="eyebrow">BODY</p>
        <p style={{ whiteSpace: "pre-wrap" }}>{post.body}</p>
      </div>
      <div className="tag-row">
        {(post.tags || []).map((tag) => (
          <span className="tag" key={tag}>
            #{tag}
          </span>
        ))}
      </div>
      <div className="image-strip">
        {images.map((image) => (
          <figure key={image.id}>
            <img src={image.url} alt={image.kind === "cover" ? "封面" : `卡片 ${image.sort_order}`} />
            <figcaption className="muted">{image.kind === "cover" ? "封面" : `卡片 ${image.sort_order}`}</figcaption>
          </figure>
        ))}
      </div>
    </div>
  );
}
