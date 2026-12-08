import { useState } from "react";
import { useAuth } from "./auth/AuthContext.jsx";
import NavBar from "./components/NavBar.jsx";
import AgendaPage from "./pages/AgendaPage.jsx";
import CustomersPage from "./pages/CustomersPage.jsx";
import LoginPage from "./pages/LoginPage.jsx";
import ServicesPage from "./pages/ServicesPage.jsx";

const PAGES = { agenda: AgendaPage, customers: CustomersPage, services: ServicesPage };

export default function App() {
  const { user, loading } = useAuth();
  const [page, setPage] = useState("agenda");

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
