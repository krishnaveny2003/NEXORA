import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { RequireAuth } from "@/modules/auth/components/RequireAuth";
import { RequireModuleAccess } from "@/modules/auth/components/RequireModuleAccess";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { isAdmin } from "@/modules/auth/permissions";
import { LoginPage } from "@/modules/auth/pages/LoginPage";
import { RegisterPage } from "@/modules/auth/pages/RegisterPage";
import { LandingPage } from "@/modules/landing/pages/LandingPage";
import { ProfilePage } from "@/modules/auth/pages/ProfilePage";
import { UsersPage } from "@/modules/auth/pages/UsersPage";
import { DashboardLayout } from "@/shared/layouts/DashboardLayout";
import { DashboardPage } from "@/modules/dashboard/pages/DashboardPage";
import { PurchasePage } from "@/modules/purchase/pages/PurchasePage";
import { PurchaseRecordPage } from "@/modules/purchase/pages/PurchaseRecordPage";
import { InventoryPage } from "@/modules/inventory/pages/InventoryPage";
import { InventoryRecordPage } from "@/modules/inventory/pages/InventoryRecordPage";
import { ProductionPage } from "@/modules/production/pages/ProductionPage";
import { ProductionRecordPage } from "@/modules/production/pages/ProductionRecordPage";
import { SalesPage } from "@/modules/sales/pages/SalesPage";
import { SalesRecordPage } from "@/modules/sales/pages/SalesRecordPage";

/** Redirect non-admin users away from admin-only routes. */
function RequireAdmin({ children }) {
  const { user } = useAuth();
  if (!isAdmin(user)) return <Navigate to="/dashboard" replace />;
  return children;
}

/** Application routes */
export function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          element={
            <RequireAuth>
              <DashboardLayout />
            </RequireAuth>
          }
        >
          <Route path="dashboard" element={<DashboardPage />} />
          <Route
            path="purchase"
            element={
              <RequireModuleAccess flag="purchase">
                <PurchasePage />
              </RequireModuleAccess>
            }
          />
          <Route
            path="purchase/:entity/:id"
            element={
              <RequireModuleAccess flag="purchase">
                <PurchaseRecordPage />
              </RequireModuleAccess>
            }
          />
          <Route
            path="inventory"
            element={
              <RequireModuleAccess flag="inventory">
                <InventoryPage />
              </RequireModuleAccess>
            }
          />
          <Route
            path="inventory/:entity/:id"
            element={
              <RequireModuleAccess flag="inventory">
                <InventoryRecordPage />
              </RequireModuleAccess>
            }
          />
          <Route
            path="production"
            element={
              <RequireModuleAccess flag="production">
                <ProductionPage />
              </RequireModuleAccess>
            }
          />
          <Route
            path="production/:entity/:id"
            element={
              <RequireModuleAccess flag="production">
                <ProductionRecordPage />
              </RequireModuleAccess>
            }
          />
          <Route
            path="sales"
            element={
              <RequireModuleAccess flag="sales">
                <SalesPage />
              </RequireModuleAccess>
            }
          />
          <Route
            path="sales/:entity/:id"
            element={
              <RequireModuleAccess flag="sales">
                <SalesRecordPage />
              </RequireModuleAccess>
            }
          />
          <Route path="profile" element={<ProfilePage />} />
          <Route
            path="admin/users"
            element={
              <RequireAdmin>
                <UsersPage />
              </RequireAdmin>
            }
          />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
