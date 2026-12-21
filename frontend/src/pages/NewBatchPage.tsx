import { FormEvent, useMemo, useState } from "react";
import { PromoType, createBatch } from "../api";

const TYPES: { id: PromoType; label: string }[] = [
  { id: "product", label: "产品宣传" },
  { id: "brand", label: "品牌宣传" },
  { id: "school", label: "学校或机构" },
  { id: "topic", label: "其他主题" },
];

const FIELDS: Record<
  PromoType,
  { subject: string; core: string; visual: string; refs: string }
> = {
  product: {
    subject: "产品名称",
    core: "核心卖点",
    visual: "产品外观说明",
    refs: "产品图或参考图",
  },
  brand: {
    subject: "品牌名称",
    core: "品牌主张",
    visual: "品牌视觉说明",
    refs: "logo、物料或品牌场景图",
  },
  school: {
    subject: "学校或机构名称",
    core: "核心信息",
    visual: "视觉主体说明",
    refs: "校园、建筑、标识或活动图",
  },
  topic: {
    subject: "主题名称",
    core: "核心信息",
    visual: "视觉说明",
    refs: "参考图",
  },
};

export default function NewBatchPage() {
  const [promoType, setPromoType] = useState<PromoType>("product");
  const [subjectName, setSubjectName] = useState("");
  const [coreMessage, setCoreMessage] = useState("");
  const [audience, setAudience] = useState("");
  const [visualBrief, setVisualBrief] = useState("");
  const [requestedCount, setRequestedCount] = useState("1");
  const [files, setFiles] = useState<FileList | null>(null);
  const [imageSource, setImageSource] = useState<"generate" | "library" | "">("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const labels = FIELDS[promoType];

  const canSubmit = useMemo(() => {
    const count = Number(requestedCount);
    const pathReady = promoType !== "school" || imageSource === "generate" || imageSource === "library";
    return (
      Boolean(promoType) &&
      pathReady &&
      subjectName.trim() !== "" &&
      coreMessage.trim() !== "" &&
      audience.trim() !== "" &&
      visualBrief.trim() !== "" &&
      count >= 1 &&
      count <= 20
    );
  }, [promoType, imageSource, subjectName, coreMessage, audience, visualBrief, requestedCount]);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!canSubmit) return;
    setSubmitting(true);
    setError("");
    const form = new FormData();
    form.set("promo_type", promoType);
    form.set("subject_name", subjectName.trim());
    form.set("core_message", coreMessage.trim());
    form.set("audience", audience.trim());
    form.set("visual_brief", visualBrief.trim());
    form.set("requested_count", requestedCount);
    form.set("image_source", promoType === "school" ? imageSource : "generate");
    Array.from(files || []).forEach((file) => form.append("references", file));
    try {
      const batch = await createBatch(form);
      window.location.assign(`/batches/${batch.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "提交失败");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section>
      <header className="page-head">
        <div>
          <p className="eyebrow">NEW BATCH</p>
          <h1>提交生产需求</h1>
        </div>
      </header>
      <form className="panel form-grid" onSubmit={onSubmit}>
        <div>
          <p className="muted">先选宣传类型</p>
          <div className="type-row">
            {TYPES.map((item) => (
              <button
                key={item.id}
                type="button"
                className={item.id === promoType ? "type-btn active" : "type-btn"}
                onClick={() => {
                  setPromoType(item.id);
                  if (item.id !== "school") setImageSource("");
                }}
              >
                {item.label}
              </button>
            ))}
          </div>
        </div>
        {promoType === "school" ? (
          <div>
            <p className="muted">请选择出图路径。系统不会根据素材库是否有图自动切换。</p>
            <div className="type-row">
              <button
                type="button"
                className={imageSource === "generate" ? "type-btn active" : "type-btn"}
                onClick={() => setImageSource("generate")}
              >
                生成配图
              </button>
              <button
                type="button"
                className={imageSource === "library" ? "type-btn active" : "type-btn"}
                onClick={() => setImageSource("library")}
              >
                素材库组帖
              </button>
            </div>
          </div>
        ) : null}
        <label>
          {labels.subject}
          <input value={subjectName} onChange={(e) => setSubjectName(e.target.value)} />
        </label>
        <label>
          {labels.core}
          <textarea value={coreMessage} onChange={(e) => setCoreMessage(e.target.value)} />
        </label>
        <label>
          目标人群
          <textarea value={audience} onChange={(e) => setAudience(e.target.value)} />
        </label>
        <label>
          {labels.visual}
          <textarea value={visualBrief} onChange={(e) => setVisualBrief(e.target.value)} />
        </label>
        <label>
          本批生成条数
          <input
            type="number"
            min={1}
            max={20}
            value={requestedCount}
            onChange={(e) => setRequestedCount(e.target.value)}
          />
        </label>
        <label>
          {labels.refs}（可选，可多选）
          <input
            type="file"
            accept="image/*"
            multiple
            onChange={(e) => setFiles(e.target.files)}
          />
        </label>
        {error ? <p className="error-text">{error}</p> : null}
        <button className="primary-btn" type="submit" disabled={!canSubmit || submitting}>
          开始生产
        </button>
      </form>
    </section>
  );
}
