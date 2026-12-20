import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { CommandCenter } from "./pages/CommandCenter";
import { PatientDetail } from "./pages/PatientDetail";
import { PatientManagement } from "./pages/PatientManagement";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<CommandCenter />} />
          <Route path="/patients" element={<PatientManagement />} />
          <Route path="/patients/:patientId" element={<PatientDetail />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
