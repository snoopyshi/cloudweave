import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import NewBatchPage from "./NewBatchPage";

test("switches fields by promo type", async () => {
  render(<NewBatchPage />);
  expect(screen.getByText("产品外观说明")).toBeInTheDocument();
  await userEvent.click(screen.getByText("学校或机构"));
  expect(screen.getByText("学校或机构名称")).toBeInTheDocument();
  expect(screen.getByText("视觉主体说明")).toBeInTheDocument();
});
