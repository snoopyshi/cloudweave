import { render, screen } from "@testing-library/react";
import BatchDetailPage from "./BatchDetailPage";

test("shows batch and post usage totals", () => {
  render(
    <BatchDetailPage
      batch={{
        id: 1,
        subject_name: "秋冬保湿面霜",
        status: "pending_review",
        usage: {
          text_calls: 3,
          input_tokens: 1200,
          output_tokens: 800,
          image_count: 5,
          reference_image_count: 2,
        },
        posts: [
          {
            id: 3,
            title: "晚上厚涂还是薄涂",
            status: "pending_review",
            usage: {
              text_calls: 1,
              input_tokens: 400,
              output_tokens: 200,
              image_count: 5,
              reference_image_count: 2,
            },
          },
        ],
      }}
    />
  );
  expect(screen.getByText("文本 3 次 · 输入 1200 / 输出 800 token · 出图 5 张 · 参考图 2 张")).toBeInTheDocument();
  expect(screen.getByText("文本 1 次 · 输入 400 / 输出 200 token · 出图 5 张 · 参考图 2 张")).toBeInTheDocument();
});
