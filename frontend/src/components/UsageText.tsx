export type UsageSummary = {
  text_calls: number;
  input_tokens: number;
  output_tokens: number;
  image_count: number;
  reference_image_count: number;
};

export const EMPTY_USAGE: UsageSummary = {
  text_calls: 0,
  input_tokens: 0,
  output_tokens: 0,
  image_count: 0,
  reference_image_count: 0,
};

export function formatUsage(usage?: Partial<UsageSummary> | null): string {
  const data = { ...EMPTY_USAGE, ...(usage || {}) };
  const parts = [
    `文本 ${data.text_calls} 次`,
    `输入 ${data.input_tokens} / 输出 ${data.output_tokens} token`,
    `出图 ${data.image_count} 张`,
  ];
  if (data.reference_image_count > 0) {
    parts.push(`参考图 ${data.reference_image_count} 张`);
  }
  return parts.join(" · ");
}

export default function UsageText({ usage }: { usage?: Partial<UsageSummary> | null }) {
  return <p className="muted usage-text">{formatUsage(usage)}</p>;
}
