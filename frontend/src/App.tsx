import { BrowserRouter, Navigate, Route, Routes, Link } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { LoginPage } from "./pages/LoginPage";
import { SignupPage } from "./pages/SignupPage";
import { QuestionnairePage } from "./pages/QuestionnairePage";
import { HistoryPage } from "./pages/HistoryPage";
import { SubmissionDetailPage } from "./pages/SubmissionDetailPage";

function ProtectedRoute({ children }: { children: JSX.Element }) {
  const { isAuthenticated } = useAuth();
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return children;
}

function Topbar() {
  const { isAuthenticated, logout } = useAuth();
  return (
    <div className="topbar">
      <div className="topbar-inner">
        <Link to="/" className="brand">
          <span className="brand-mark">◆</span> Career Navigator
        </Link>
        {isAuthenticated && (
          <div style={{ display: "flex", gap: "1.25rem", alignItems: "center" }}>
            <Link to="/history" style={{ fontSize: "0.9rem", textDecoration: "none" }}>
              History
            </Link>
            <button className="helper-link" onClick={logout}>
              Log out
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

function AppRoutes() {
  return (
    <>
      <Topbar />
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <QuestionnairePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/history"
          element={
            <ProtectedRoute>
              <HistoryPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/submission/:id"
          element={
            <ProtectedRoute>
              <SubmissionDetailPage />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
