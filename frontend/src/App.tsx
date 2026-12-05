import { BrowserRouter, Routes, Route } from "react-router-dom";
import Home from "./pages/Home";
import Services from "./pages/Services";
import ServiceDetail from "./pages/ServiceDetail";
import Assistant from "./pages/Assistant";
import DocumentCheck from "./pages/DocumentCheck";
import Sources from "./pages/Sources";
import SourceReview from "./pages/SourceReview";
import NotFound from "./pages/NotFound";
import FirstJob from "./pages/FirstJob";

export default function App() {
  return <BrowserRouter><Routes>
    <Route path="/" element={<Home />} />
    <Route path="/services" element={<Services />} />
    <Route path="/services/:id" element={<ServiceDetail />} />
    <Route path="/assistant" element={<Assistant />} />
    <Route path="/document-check" element={<DocumentCheck />} />
    <Route path="/prepare" element={<DocumentCheck journey />} />
    <Route path="/first-job" element={<FirstJob />} />
    <Route path="/sources" element={<Sources />} />
    <Route path="/review" element={<SourceReview />} />
    <Route path="/review/:docCode" element={<SourceReview />} />
    <Route path="*" element={<NotFound />} />
  </Routes></BrowserRouter>;
}
