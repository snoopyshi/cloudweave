export type PromoType = "product" | "brand" | "school" | "topic";

export type UsageSummary = {
  text_calls: number;
  input_tokens: number;
  output_tokens: number;
  image_count: number;
  reference_image_count: number;
};

export type BatchSummary = {
  id: number;
  promo_type: PromoType | string;
  subject_name: string;
  requested_count: number;
  status: string;
  created_at: string;
  usage?: UsageSummary;
  image_source?: "generate" | "library" | string;
  error_message?: string;
};

export type AlbumImage = {
  id: number;
  original_name: string;
  file_path?: string;
  url: string;
};

export type Album = {
  id: number;
  name: string;
  image_count: number;
  created_at?: string | null;
  images: AlbumImage[];
};

export type PostImage = {
  id: number;
  kind: "cover" | "card" | string;
  sort_order: number;
  file_path: string;
  url: string;
};

export type PostRevision = {
  id: number;
  title: string;
  body: string;
  tags: string[];
  image_snapshot: string;
  created_at: string | null;
};

export type Post = {
  id: number;
  batch_id: number;
  topic_id: number;
  title: string;
  body: string;
  tags: string[];
  status: string;
  error_message: string;
  images: PostImage[];
  revisions?: PostRevision[];
  usage?: UsageSummary;
};

export type BatchDetail = BatchSummary & {
  core_message: string;
  audience: string;
  visual_brief: string;
  references: { id: number; original_name: string; file_path: string; url: string }[];
  topics: { id: number; sort_order: number; title: string }[];
  posts: Post[];
};

async function parse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail = "请求失败";
    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {
      detail = response.statusText || detail;
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return response.json() as Promise<T>;
}

export async function fetchHealth() {
  return parse<{ status: string; name: string }>(await fetch("/api/health"));
}

export async function fetchBatches() {
  return parse<BatchSummary[]>(await fetch("/api/batches"));
}

export async function fetchBatch(id: number) {
  return parse<BatchDetail>(await fetch(`/api/batches/${id}`));
}

export async function fetchPost(id: number) {
  return parse<Post>(await fetch(`/api/posts/${id}`));
}

export async function fetchAlbums() {
  return parse<Album[]>(await fetch("/api/albums"));
}

export async function createAlbum(name: string) {
  return parse<Album>(
    await fetch("/api/albums", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    })
  );
}

export async function renameAlbum(id: number, name: string) {
  return parse<Album>(
    await fetch(`/api/albums/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name }),
    })
  );
}

export async function uploadAlbumImages(id: number, files: FileList | File[]) {
  const form = new FormData();
  Array.from(files).forEach((file) => form.append("files", file));
  return parse<Album>(
    await fetch(`/api/albums/${id}/images`, {
      method: "POST",
      body: form,
    })
  );
}

export async function createBatch(form: FormData) {
  return parse<BatchSummary>(
    await fetch("/api/batches", {
      method: "POST",
      body: form,
    })
  );
}

export async function approvePost(id: number) {
  return parse<Post>(await fetch(`/api/posts/${id}/approve`, { method: "POST" }));
}

export async function redoPost(id: number, mode: "copy" | "images" | "all") {
  return parse<Post>(
    await fetch(`/api/posts/${id}/redo`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ mode }),
    })
  );
}

export function downloadPostUrl(id: number) {
  return `/api/posts/${id}/download`;
}

export function exportBatchUrl(id: number) {
  return `/api/batches/${id}/export`;
}

export const PROMO_LABELS: Record<string, string> = {
  product: "产品宣传",
  brand: "品牌宣传",
  school: "学校或机构宣传",
  topic: "其他主题",
};

export const STATUS_LABELS: Record<string, string> = {
  producing: "生产中",
  pending_review: "待审核",
  partial_approved: "部分已通过",
  approved: "全部已通过",
  generating: "生成中",
  redoing: "重做中",
  failed: "失败",
};

export const IMAGE_SOURCE_LABELS: Record<string, string> = {
  generate: "生成配图",
  library: "素材库组帖",
};
