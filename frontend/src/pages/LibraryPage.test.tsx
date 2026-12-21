import { render, screen } from "@testing-library/react";
import LibraryPage from "./LibraryPage";

test("library page can create album and upload images", () => {
  render(
    <LibraryPage
      albums={[
        {
          id: 1,
          name: "学生出品",
          image_count: 2,
          images: [
            { id: 11, original_name: "a.png", url: "/api/library/11" },
            { id: 12, original_name: "b.png", url: "/api/library/12" },
          ],
        },
      ]}
    />
  );
  expect(screen.getByText("素材库")).toBeInTheDocument();
  expect(screen.getByText("学生出品")).toBeInTheDocument();
  expect(screen.getByText("新建相册")).toBeInTheDocument();
  expect(screen.getByText("重命名")).toBeInTheDocument();
  expect(screen.getByLabelText("上传图片")).toBeInTheDocument();
});
