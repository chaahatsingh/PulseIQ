import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import DashboardPage from "./pages/DashboardPage";
import TopicPage from "./pages/TopicPage";
import ModulePage from "./pages/ModulePage";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<DashboardPage />} />
        <Route path="modules/:category" element={<ModulePage />} />
        <Route path="topics/:topicId" element={<TopicPage />} />
        <Route path="*" element={<p className="state">Page not found.</p>} />
      </Route>
    </Routes>
  );
}
