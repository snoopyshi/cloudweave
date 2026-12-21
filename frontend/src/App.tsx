import { Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "./components/AppLayout";
import BatchDetailPage from "./pages/BatchDetailPage";
import BatchListPage from "./pages/BatchListPage";
import HistoryPage from "./pages/HistoryPage";
import LibraryPage from "./pages/LibraryPage";
import NewBatchPage from "./pages/NewBatchPage";
import PostReviewPage from "./pages/PostReviewPage";

export default function App() {
  return (
    <Routes>
      <Route element={<AppLayout />}>
        <Route path="/" element={<BatchListPage />} />
        <Route path="/batches/new" element={<NewBatchPage />} />
        <Route path="/batches/:id" element={<BatchDetailPage />} />
        <Route path="/posts/:id" element={<PostReviewPage />} />
        <Route path="/library" element={<LibraryPage />} />
        <Route path="/history" element={<HistoryPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  );
}
