import { useState } from "react";
import { useAuth } from "./auth/AuthContext.jsx";
import NavBar from "./components/NavBar.jsx";
import AppointmentsPage from "./pages/AppointmentsPage.jsx";
import CustomersPage from "./pages/CustomersPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ServicesPage from "./pages/ServicesPage.jsx";

const PAGES = {
  appointments: AppointmentsPage,
  customers: CustomersPage,
  services: ServicesPage,
};

export default function App() {
  const { user, loading } = useAuth();
  const [page, setPage] = useState("appointments");

  if (loading) return <p>Loading...</p>;
  if (!user) return <LoginPage />;

  const Page = PAGES[page];
  return (
    <>
      <NavBar page={page} onNavigate={setPage} />
      <main>
        <Page />
      </main>
    </>
  );
}
