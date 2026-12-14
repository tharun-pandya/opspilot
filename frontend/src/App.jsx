import { Route, Routes } from "react-router-dom";
import NavBar from "./components/NavBar";
import UploadPage from "./pages/UploadPage";
import ReviewPage from "./pages/ReviewPage";
import SchedulePage from "./pages/SchedulePage";
import DisruptionsPage from "./pages/DisruptionsPage";
import ExplainPage from "./pages/ExplainPage";

export default function App() {
  return (
    <div className="app-shell d-flex flex-column min-vh-100">
      <NavBar />
      <main className="container app-main py-4">
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/review" element={<ReviewPage />} />
          <Route path="/schedule" element={<SchedulePage />} />
          <Route path="/disruptions" element={<DisruptionsPage />} />
          <Route path="/explain" element={<ExplainPage />} />
        </Routes>
      </main>
    </div>
  );
}
