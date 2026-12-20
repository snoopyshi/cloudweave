import { render, screen } from "@testing-library/react";
import PostReviewPage from "./PostReviewPage";

test("pending post shows approve and redo only", () => {
  render(<PostReviewPage post={{
    id: 3,
    title: "晚上厚涂还是薄涂",
    body: "正文",
    tags: ["秋冬保湿"],
    status: "pending_review",
    images: [],
  }} />);
  expect(screen.getByText("通过")).toBeInTheDocument();
  expect(screen.getByText("重做")).toBeInTheDocument();
  expect(screen.queryByText("保存修改")).not.toBeInTheDocument();
});
