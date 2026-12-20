import { render, screen } from "@testing-library/react";
import BatchDetailPage from "./BatchDetailPage";

test("shows pending review action", async () => {
  render(<BatchDetailPage batch={{
    id: 1,
    subject_name: "秋冬保湿面霜",
    status: "pending_review",
    posts: [{ id: 3, title: "晚上厚涂还是薄涂", status: "pending_review" }],
  }} />);
  expect(screen.getByText("去审核")).toBeInTheDocument();
});
