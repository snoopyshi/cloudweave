import { render, screen } from "@testing-library/react";
import HistoryPage from "./HistoryPage";

test("history shows promo type and open action", () => {
  render(<HistoryPage batches={[{
    id: 1,
    promo_type: "school",
    subject_name: "江南大学",
    status: "approved",
  }]} />);
  expect(screen.getByText("江南大学")).toBeInTheDocument();
  expect(screen.getByText("打开批次")).toBeInTheDocument();
});
