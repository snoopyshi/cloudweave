import { FormEvent, useEffect, useState } from "react";
import { Album, createAlbum, fetchAlbums, renameAlbum, uploadAlbumImages } from "../api";

function LibraryView({
  albums,
  onCreate,
  onRename,
  onUpload,
}: {
  albums: Album[];
  onCreate?: (name: string) => Promise<void> | void;
  onRename?: (id: number, name: string) => Promise<void> | void;
  onUpload?: (id: number, files: FileList) => Promise<void> | void;
}) {
  const [name, setName] = useState("");
  const [renames, setRenames] = useState<Record<number, string>>({});
  const [error, setError] = useState("");

  async function submitCreate(event: FormEvent) {
    event.preventDefault();
    if (!name.trim() || !onCreate) return;
    try {
      await onCreate(name.trim());
      setName("");
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建失败");
    }
  }

  return (
    <section>
      <header className="page-head">
        <div>
          <p className="eyebrow">LIBRARY</p>
          <h1>素材库</h1>
        </div>
      </header>
      <form className="panel form-grid" onSubmit={submitCreate}>
        <label>
          相册名称
          <input value={name} onChange={(e) => setName(e.target.value)} placeholder="例如：学生出品" />
        </label>
        <button className="primary-btn" type="submit">
          新建相册
        </button>
        {error ? <p className="error-text">{error}</p> : null}
      </form>
      <div className="form-grid" style={{ marginTop: 16 }}>
        {albums.length === 0 ? <div className="empty-card">还没有相册。先按内容类型新建，例如日常教学、教室环境、学生出品。</div> : null}
        {albums.map((album) => (
          <article key={album.id} className="panel">
            <div className="row-between">
              <h2>{album.name}</h2>
              <span className="muted">{album.image_count} 张</span>
            </div>
            <div className="row-between" style={{ marginTop: 12 }}>
              <input
                value={renames[album.id] ?? album.name}
                onChange={(e) => setRenames((current) => ({ ...current, [album.id]: e.target.value }))}
              />
              <button
                className="ghost-btn"
                type="button"
                onClick={() => onRename?.(album.id, (renames[album.id] ?? album.name).trim())}
              >
                重命名
              </button>
            </div>
            <label style={{ marginTop: 12 }}>
              上传图片
              <input
                aria-label="上传图片"
                type="file"
                accept="image/*"
                multiple
                onChange={(e) => {
                  if (e.target.files && e.target.files.length > 0) {
                    onUpload?.(album.id, e.target.files);
                  }
                }}
              />
            </label>
            {album.images.length > 0 ? (
              <div className="image-strip" style={{ marginTop: 12 }}>
                {album.images.map((image) => (
                  <img key={image.id} src={image.url} alt={image.original_name} />
                ))}
              </div>
            ) : (
              <p className="muted">这个相册还没有图片。</p>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

export default function LibraryPage({ albums }: { albums?: Album[] }) {
  const [remote, setRemote] = useState<Album[]>([]);
  const [error, setError] = useState("");

  async function reload() {
    const data = await fetchAlbums();
    setRemote(data);
  }

  useEffect(() => {
    if (albums) return;
    reload().catch((err: Error) => setError(err.message));
  }, [albums]);

  if (albums) {
    return <LibraryView albums={albums} />;
  }
  if (error) return <p className="error-text">{error}</p>;
  return (
    <LibraryView
      albums={remote}
      onCreate={async (name) => {
        await createAlbum(name);
        await reload();
      }}
      onRename={async (id, name) => {
        await renameAlbum(id, name);
        await reload();
      }}
      onUpload={async (id, files) => {
        await uploadAlbumImages(id, files);
        await reload();
      }}
    />
  );
}
