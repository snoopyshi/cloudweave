import { render, screen } from "@testing-library/react";
import UsageText from "./UsageText";

test("renders usage without money", () => {
  render(
    <UsageText
      usage={{
        text_calls: 3,
        input_tokens: 1200,
        output_tokens: 800,
        image_count: 5,
        reference_image_count: 0,
      }}
    />
  );
  expect(screen.getByText("文本 3 次 · 输入 1200 / 输出 800 token · 出图 5 张")).toBeInTheDocument();
  expect(screen.queryByText(/元|金额|费用/)).not.toBeInTheDocument();
});

test("shows reference image count when present", () => {
  render(
    <UsageText
      usage={{
        text_calls: 3,
        input_tokens: 1200,
        output_tokens: 800,
        image_count: 5,
        reference_image_count: 4,
      }}
    />
  );
  expect(screen.getByText(/参考图 4 张/)).toBeInTheDocument();
});
