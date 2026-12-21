import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import NewBatchPage from "./NewBatchPage";

test("school promo requires choosing generate or library path", async () => {
  render(<NewBatchPage />);
  expect(screen.queryByText("生成配图")).not.toBeInTheDocument();
  await userEvent.click(screen.getByText("学校或机构"));
  expect(screen.getByText("生成配图")).toBeInTheDocument();
  expect(screen.getByText("素材库组帖")).toBeInTheDocument();
  await userEvent.type(screen.getByLabelText("学校或机构名称"), "江南大学");
  await userEvent.type(screen.getByLabelText("核心信息"), "学生出品展示");
  await userEvent.type(screen.getByLabelText("目标人群"), "高中生和家长");
  await userEvent.type(screen.getByLabelText("视觉主体说明"), "江南园林式校园");
  expect(screen.getByRole("button", { name: "开始生产" })).toBeDisabled();
  await userEvent.click(screen.getByText("素材库组帖"));
  expect(screen.getByRole("button", { name: "开始生产" })).toBeEnabled();
});

test("product promo still uses generated images only", async () => {
  render(<NewBatchPage />);
  expect(screen.queryByText("素材库组帖")).not.toBeInTheDocument();
});
