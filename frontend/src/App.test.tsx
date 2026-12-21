import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import App from "./App";

test("renders brand and nav", () => {
  render(
    <MemoryRouter>
      <App />
    </MemoryRouter>
  );
  expect(screen.getByText("织云")).toBeInTheDocument();
  expect(screen.getByText("生产批次")).toBeInTheDocument();
  expect(screen.getByText("新建生产")).toBeInTheDocument();
  expect(screen.getByText("历史库")).toBeInTheDocument();
  expect(screen.getByText("素材库")).toBeInTheDocument();
});
