import { Link, NavLink, Outlet } from "react-router-dom";
import { useDispatch } from "react-redux";
import { useTranslation } from "react-i18next";
import { logout } from "@/modules/auth/authSlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { LanguageSwitcher } from "@/shared/components/Language/LanguageSwitcher";
import { Badge } from "@/shared/components/ui/badge";
import { Button } from "@/shared/components/ui/button";
import { Separator } from "@/shared/components/ui/separator";
import { cn } from "@/shared/utils/cn";
import { isAdmin } from "@/modules/auth/permissions";
import {
  LayoutDashboard,
  Package,
  Warehouse,
  Factory,
  ShoppingCart,
  LogOut,
  User,
  Users,
} from "lucide-react";
import { AppLogoLink } from "@/shared/components/Brand/AppLogo";
import { Avatar } from "@/shared/components/ui/avatar";
import { getStoredAvatar, getUserInitials } from "@/modules/auth/utils/profileAvatar";

const navLinkClass = ({ isActive }) =>
  cn(
    "flex items-center gap-2 rounded-md px-3 py-2 text-sm transition-colors",
    isActive ? "bg-primary text-primary-foreground" : "hover:bg-muted"
  );

/** Main app shell with sidebar navigation */
export function DashboardLayout() {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const { user, access } = useAuth();

  const links = [
    { to: "/", labelKey: "nav.dashboard", icon: LayoutDashboard, show: access.dashboard },
    { to: "/purchase", labelKey: "nav.purchasing", icon: Package, show: access.purchase },
    { to: "/inventory", labelKey: "nav.stock", icon: Warehouse, show: access.inventory },
    { to: "/production", labelKey: "nav.production", icon: Factory, show: access.production },
    { to: "/sales", labelKey: "nav.sales", icon: ShoppingCart, show: access.sales },
    { to: "/profile", labelKey: "nav.profile", icon: User, show: true },
    { to: "/admin/users", labelKey: "nav.users", icon: Users, show: isAdmin(user) },
  ].filter((item) => item.show);

  const avatarSrc = user ? getStoredAvatar(user.user_id) : null;
  const initials = getUserInitials(user);

  function handleLogout() {
    dispatch(logout());
  }

  return (
    <div className="flex min-h-screen">
      {/* Sticky sidebar: nav scrolls; logout stays visible */}
      <aside className="sticky top-0 flex h-screen w-56 shrink-0 flex-col border-e bg-card">
        <div className="shrink-0 border-b px-4 py-4">
          <AppLogoLink to="/" size="sidebar" className="mb-2" />
          {user && (
            <Link
              to="/profile"
              className="mt-2 flex items-center gap-2 rounded-md p-1 transition-colors hover:bg-muted"
            >
              <Avatar
                src={avatarSrc}
                initials={initials}
                className="h-10 w-10"
                imageClassName="h-10 w-10"
              />
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">
                  {user.first_name} {user.last_name}
                </p>
                <div className="mt-1 flex flex-wrap gap-1">
                  <Badge variant="secondary" className="text-[10px] capitalize">
                    {user.department}
                  </Badge>
                  <Badge variant="outline" className="text-[10px] capitalize">
                    {user.role}
                  </Badge>
                </div>
              </div>
            </Link>
          )}
        </div>

        <nav className="min-h-0 flex-1 space-y-1 overflow-y-auto p-3">
          {links.map(({ to, labelKey, icon: Icon }) => (
            <NavLink key={to} to={to} end={to === "/"} className={navLinkClass}>
              <Icon className="h-4 w-4 shrink-0" />
              {t(labelKey)}
            </NavLink>
          ))}
        </nav>

        <div className="shrink-0 space-y-3 border-t bg-card p-3">
          <LanguageSwitcher />
          <Button variant="ghost" className="w-full justify-start gap-2" onClick={handleLogout}>
            <LogOut className="h-4 w-4" />
            {t("nav.logout")}
          </Button>
        </div>
      </aside>

      <main className="min-w-0 flex-1 overflow-auto bg-background p-4 sm:p-6">
        <div className="mx-auto w-full max-w-6xl">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
