import { BrowserRouter, Routes, Route } from "react-router-dom";
import { LoginPage } from "@/pages/auth/LoginPage";
import { RegisterPage } from "@/pages/auth/RegisterPage";
import { ForgotPasswordPage } from "@/pages/auth/ForgotPasswordPage";
import { ResetPasswordPage } from "@/pages/auth/ResetPasswordPage";
import { DashboardHome } from "@/pages/DashboardHome";
import { RaiseTicketPage } from "@/pages/employee/RaiseTicketPage";
import { TicketsListPage } from "@/pages/shared/TicketsListPage";
import { TicketDetailPage } from "@/pages/shared/TicketDetailPage";
import { AnalyticsPage } from "@/pages/manager/AnalyticsPage";
import { AdminUsersPage } from "@/pages/admin/AdminUsersPage";
import { AdminOrgPage } from "@/pages/admin/AdminOrgPage";
import { AdminSystemPage } from "@/pages/admin/AdminSystemPage";
import { SettingsPage } from "@/pages/shared/SettingsPage";
import { ProtectedRoute } from "@/components/shared/ProtectedRoute";
import { DashboardLayout } from "@/components/layout/DashboardLayout";

function Protected({ title, roles, children }: { title: string; roles?: any; children: React.ReactNode }) {
  return (
    <ProtectedRoute roles={roles}>
      <DashboardLayout title={title}>{children}</DashboardLayout>
    </ProtectedRoute>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/forgot-password" element={<ForgotPasswordPage />} />
        <Route path="/reset-password" element={<ResetPasswordPage />} />

        <Route path="/" element={<Protected title="Dashboard"><DashboardHome /></Protected>} />
        <Route path="/tickets/new" element={<Protected title="Raise Ticket" roles={["employee"]}><RaiseTicketPage /></Protected>} />
        <Route path="/tickets" element={<Protected title="Tickets"><TicketsListPage /></Protected>} />
        <Route path="/tickets/:id" element={<Protected title="Ticket Detail"><TicketDetailPage /></Protected>} />
        <Route
          path="/analytics"
          element={
            <Protected title="Analytics" roles={["manager", "team_lead", "super_admin"]}>
              <AnalyticsPage />
            </Protected>
          }
        />
        <Route path="/users" element={<Protected title="Users" roles={["super_admin"]}><AdminUsersPage /></Protected>} />
        <Route path="/org" element={<Protected title="Departments & Branches" roles={["super_admin"]}><AdminOrgPage /></Protected>} />
        <Route path="/admin" element={<Protected title="System Controls" roles={["super_admin"]}><AdminSystemPage /></Protected>} />
        <Route path="/settings" element={<Protected title="Settings"><SettingsPage /></Protected>} />
      </Routes>
    </BrowserRouter>
  );
}
