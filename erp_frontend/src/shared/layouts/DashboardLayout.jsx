import { useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { useDispatch } from "react-redux";
import { useTranslation } from "react-i18next";
import { logout } from "@/modules/auth/authSlice";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { fetchNotifications } from "@/modules/inventory/services/inventoryService";
import { LanguageSwitcher } from "@/shared/components/Language/LanguageSwitcher";
import { Button } from "@/shared/components/ui/button";
import { cn } from "@/shared/utils/cn";
import { getApiErrorMessage } from "@/shared/utils/apiError";
import { isAdmin } from "@/modules/auth/permissions";
import {
  MODULE_SEARCH_EVENT,
  SearchInput,
} from "@/shared/components/Search/SearchInput";
import {
  Bell,
  ChevronDown,
  ChevronLeft,
  LayoutDashboard,
  Package,
  Warehouse,
  Factory,
  ShoppingCart,
  LogOut,
  User,
  Users,
  Menu,
  Loader2,
  Search,
} from "lucide-react";
import { AppLogoLink, AppLogoMark } from "@/shared/components/Brand/AppLogo";
import { Avatar } from "@/shared/components/ui/avatar";
import { getStoredAvatar, getUserInitials } from "@/modules/auth/utils/profileAvatar";
import {
  Dialog,
  DialogContent,
  DialogTitle,
  DialogTrigger,
} from "@/shared/components/ui/dialog";

const navLinkClass = ({ isActive }) =>
  cn(
    "group flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium transition-all duration-200",
    isActive
      ? "bg-teal text-white shadow-[0_8px_24px_rgba(78,141,156,0.22)]"
      : "text-slate-300 hover:bg-white/[0.08] hover:text-white"
  );

const mobileNavLinkClass = ({ isActive }) =>
  cn(
    "flex items-center gap-3 rounded-xl px-3 py-3 text-sm font-medium transition-all duration-200",
    isActive
      ? "bg-teal text-white shadow-sm"
      : "text-slate-300 hover:bg-white/[0.08] hover:text-white"
  );

function getPageTitle(pathname, t) {
  if (pathname.startsWith("/purchase")) return t("nav.purchasing");
  if (pathname.startsWith("/inventory")) return t("nav.stock");
  if (pathname.startsWith("/production")) return t("nav.production");
  if (pathname.startsWith("/sales")) return t("nav.sales");
  if (pathname.startsWith("/profile")) return t("nav.profile");
  if (pathname.startsWith("/admin/users")) return t("nav.users");
  return t("nav.dashboard");
}

function DashboardTitle({ label }) {
  return (
    <div className="w-fit max-w-full">
      <h1 className="truncate text-3xl font-bold leading-tight tracking-[-0.035em] text-[#0B2342] sm:text-4xl">
        {label}
      </h1>
    </div>
  );
}

/** Main app shell with sidebar navigation */
export function DashboardLayout() {
  const { t } = useTranslation();
  const dispatch = useDispatch();
  const location = useLocation();
  const { user, access } = useAuth();
  const [mobileOpenPath, setMobileOpenPath] = useState(null);
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [activeHeaderMenu, setActiveHeaderMenu] = useState(null);
  const [notifications, setNotifications] = useState([]);
  const [notificationsLoading, setNotificationsLoading] = useState(false);
  const [notificationsError, setNotificationsError] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [searchNotice, setSearchNotice] = useState(null);
  const headerControlsRef = useRef(null);
  const mobileOpen = mobileOpenPath === location.pathname;
  const currentModuleSearchSupported = [
    "/sales",
    "/purchase",
    "/inventory",
    "/production",
  ].includes(location.pathname);

  function handleMobileOpenChange(open) {
    setMobileOpenPath(open ? location.pathname : null);
  }

  useEffect(() => {
    if (!activeHeaderMenu) return undefined;

    function handlePointerDown(event) {
      if (!headerControlsRef.current?.contains(event.target)) {
        setActiveHeaderMenu(null);
      }
    }

    function handleKeyDown(event) {
      if (event.key === "Escape") setActiveHeaderMenu(null);
    }

    document.addEventListener("pointerdown", handlePointerDown);
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("pointerdown", handlePointerDown);
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [activeHeaderMenu]);

  const workspaceLinks = [
    { to: "/dashboard", labelKey: "nav.dashboard", icon: LayoutDashboard, show: access.dashboard },
    { to: "/purchase", labelKey: "nav.purchasing", icon: Package, show: access.purchase },
    { to: "/inventory", labelKey: "nav.stock", icon: Warehouse, show: access.inventory },
    { to: "/production", labelKey: "nav.production", icon: Factory, show: access.production },
    { to: "/sales", labelKey: "nav.sales", icon: ShoppingCart, show: access.sales },
  ].filter((item) => item.show);

  const accountLinks = [
    { to: "/profile", labelKey: "nav.profile", icon: User, show: true },
    { to: "/admin/users", labelKey: "nav.users", icon: Users, show: isAdmin(user) },
  ].filter((item) => item.show);

  const avatarSrc = user ? getStoredAvatar(user.user_id) : null;
  const initials = getUserInitials(user);
  const pageTitle = getPageTitle(location.pathname, t);
  const displayName = user
    ? [user.first_name, user.last_name].filter(Boolean).join(" ")
    : "";
  const userDepartmentRole = [user?.department, user?.role].filter(Boolean).join(" · ");

  function handleLogout() {
    setActiveHeaderMenu(null);
    dispatch(logout());
  }

  async function handleNotificationsToggle() {
    if (activeHeaderMenu === "notifications") {
      setActiveHeaderMenu(null);
      return;
    }

    setActiveHeaderMenu("notifications");
    if (!access.inventory) return;

    setNotificationsLoading(true);
    setNotificationsError(null);
    try {
      const items = await fetchNotifications({ status: "pending_validation", limit: 5 });
      setNotifications(items);
    } catch (error) {
      setNotificationsError(getApiErrorMessage(error, "Failed to load notifications"));
    } finally {
      setNotificationsLoading(false);
    }
  }

  function handleSearchSubmit(event) {
    event.preventDefault();
    if (!currentModuleSearchSupported) {
      setSearchNotice(t("dashboard.searchUnavailable"));
      return;
    }

    setSearchNotice(null);
    window.dispatchEvent(
      new CustomEvent(MODULE_SEARCH_EVENT, {
        detail: { query: searchQuery.trim() },
      })
    );
  }

  function handleSearchChange(value) {
    setSearchQuery(value);
    setSearchNotice(null);
  }

  function clearSearch() {
    setSearchQuery("");
    setSearchNotice(null);
    if (currentModuleSearchSupported) {
      window.dispatchEvent(
        new CustomEvent(MODULE_SEARCH_EVENT, { detail: { query: "" } })
      );
    }
  }

  function renderDesktopLinks() {
    return (
      <>
        <SidebarNavGroup
          label={t("nav.workspace")}
          links={workspaceLinks}
          collapsed={sidebarCollapsed}
        />
        {accountLinks.length ? (
          <SidebarNavGroup
            label={t("nav.account")}
            links={accountLinks}
            collapsed={sidebarCollapsed}
          />
        ) : null}
      </>
    );
  }

  function renderMobileLinks() {
    return (
      <>
        {[...workspaceLinks, ...accountLinks].map(({ to, labelKey, icon: Icon }) => (
          <NavLink key={to} to={to} end={to === "/"} className={mobileNavLinkClass}>
            <Icon className="h-4 w-4 shrink-0" />
            {t(labelKey)}
          </NavLink>
        ))}
      </>
    );
  }

  return (
    <div className="flex min-h-screen overflow-x-hidden bg-soft-white">
      <aside
        className={cn(
          "sticky top-0 hidden h-screen shrink-0 flex-col bg-navy text-white transition-[width] duration-200 ease-in-out lg:flex",
          sidebarCollapsed ? "w-[5.25rem]" : "w-60"
        )}
      >
        <div
          className={cn(
            "flex shrink-0 items-center border-b border-white/[0.08]",
            sidebarCollapsed
              ? "h-24 flex-col justify-center gap-1 px-2"
              : "h-20 gap-3 px-4"
          )}
        >
          {!sidebarCollapsed ? (
            <div className="flex h-16 min-w-0 flex-1 items-center overflow-hidden rounded-xl bg-white px-2 shadow-sm">
              <AppLogoLink to="/dashboard" size="sidebar" />
            </div>
          ) : (
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-white p-1.5 shadow-sm">
              <AppLogoMark className="h-full w-full" />
            </div>
          )}
          <button
            type="button"
            className={cn(
              "flex h-9 w-9 shrink-0 items-center justify-center rounded-lg text-slate-300 transition-colors hover:bg-white/10 hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
            )}
            aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            title={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!sidebarCollapsed}
            onClick={() => setSidebarCollapsed((collapsed) => !collapsed)}
          >
            <ChevronLeft className={cn("h-4 w-4 transition-transform", sidebarCollapsed && "rotate-180")} />
          </button>
        </div>

        <nav
          className={cn(
            "min-h-0 flex-1 space-y-5 overflow-y-auto py-4",
            sidebarCollapsed ? "px-2" : "px-3"
          )}
        >
          {renderDesktopLinks()}
        </nav>

        <div className="shrink-0 space-y-2 border-t border-white/[0.08] p-3">
          {user && (
            <Link
              to="/profile"
              title={sidebarCollapsed ? displayName : undefined}
              aria-label={t("nav.profile")}
              className={cn(
                "flex items-center rounded-xl border border-white/[0.08] bg-white/[0.04] transition-colors hover:bg-white/[0.08]",
                sidebarCollapsed ? "justify-center p-2" : "gap-3 p-3"
              )}
            >
              <Avatar
                src={avatarSrc}
                initials={initials}
                className="h-10 w-10 shrink-0 border border-white/10"
                imageClassName="h-10 w-10"
              />
              {!sidebarCollapsed && (
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-semibold text-white">{displayName}</p>
                  <p className="mt-0.5 truncate text-xs text-slate-400">
                    {userDepartmentRole}
                  </p>
                </div>
              )}
            </Link>
          )}
          <Button
            variant="ghost"
            aria-label={t("nav.logout")}
            className={cn(
              "h-10 text-slate-300 hover:bg-white/[0.08] hover:text-white",
              sidebarCollapsed ? "w-full justify-center px-0" : "w-full justify-start gap-3"
            )}
            onClick={handleLogout}
          >
            <LogOut className="h-4 w-4" />
            {!sidebarCollapsed && t("nav.logout")}
          </Button>
        </div>
      </aside>

      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-40 flex h-16 items-center justify-between gap-3 border-b border-slate-200/80 bg-white/95 px-4 backdrop-blur sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <Dialog open={mobileOpen} onOpenChange={handleMobileOpenChange}>
              <DialogTrigger asChild>
                <Button
                  variant="outline"
                  size="icon"
                  className="shrink-0 lg:hidden"
                  aria-label="Open navigation"
                >
                  <Menu className="h-5 w-5" />
                </Button>
              </DialogTrigger>
              <DialogContent className="left-0 top-0 h-full max-w-[280px] translate-x-0 translate-y-0 rounded-none border-0 p-0 rtl:left-auto rtl:right-0 sm:rounded-none">
                <DialogTitle className="sr-only">Navigation</DialogTitle>
                <div className="flex h-full flex-col bg-navy text-white">
                  <div className="flex h-20 items-center border-b border-white/[0.08] px-4">
                    <div className="flex h-16 w-full items-center overflow-hidden rounded-lg bg-white px-2">
                      <AppLogoLink to="/dashboard" size="sidebar" />
                    </div>
                  </div>
                  <nav className="flex-1 space-y-1 overflow-y-auto p-3">
                    {renderMobileLinks()}
                  </nav>
                  <div className="border-t border-white/[0.08] p-3">
                    {user && (
                      <Link
                        to="/profile"
                        onClick={() => handleMobileOpenChange(false)}
                        className="mb-3 flex items-center gap-3 rounded-xl border border-white/[0.08] bg-white/[0.04] p-3 transition-colors hover:bg-white/[0.08]"
                      >
                        <Avatar
                          src={avatarSrc}
                          initials={initials}
                          className="h-10 w-10 border border-white/10"
                          imageClassName="h-10 w-10"
                        />
                        <div className="min-w-0">
                          <p className="truncate text-sm font-semibold text-white">
                            {displayName}
                          </p>
                          <p className="truncate text-xs text-slate-400">
                            {userDepartmentRole}
                          </p>
                        </div>
                      </Link>
                    )}
                    <LanguageSwitcher
                      compact
                      className="mb-3 [&_[role=combobox]]:border-slate-700 [&_[role=combobox]]:bg-white/10 [&_[role=combobox]]:text-white"
                    />
                    <Button
                      variant="ghost"
                      className="w-full justify-start gap-3 text-slate-300 hover:bg-white/[0.07] hover:text-white"
                      onClick={handleLogout}
                    >
                      <LogOut className="h-4 w-4" />
                      {t("nav.logout")}
                    </Button>
                  </div>
                </div>
              </DialogContent>
            </Dialog>

            <div className="min-w-0">
              {location.pathname === "/dashboard" ? (
                <DashboardTitle label={pageTitle} />
              ) : (
                <h1 className="relative inline-block max-w-full truncate pb-1 text-2xl font-extrabold leading-tight tracking-[-0.035em] text-[#123458] after:absolute after:bottom-0 after:left-0 after:h-[3px] after:w-9 after:rounded-full after:bg-[#4E8D9C] sm:text-[1.85rem]">
                  {pageTitle}
                </h1>
              )}
            </div>
          </div>

          <form
            onSubmit={handleSearchSubmit}
            className="relative hidden min-w-0 flex-1 md:block md:max-w-md"
          >
            <div className="flex items-center gap-2">
              <SearchInput
                value={searchQuery}
                onChange={handleSearchChange}
                onClear={clearSearch}
                placeholder={t("dashboard.searchPlaceholder")}
                showClearButton={false}
                showSearchIcon={false}
                className="!min-w-0 w-full"
                inputClassName="h-10 rounded-xl border-slate-200 bg-slate-50 text-sm shadow-sm transition-colors focus:bg-white focus-visible:ring-2 focus-visible:ring-teal"
              />
              <Button
                type="submit"
                variant="secondary"
                size="icon"
                aria-label={t("common.search")}
                className="shrink-0 rounded-xl"
              >
                <Search className="h-4 w-4" />
              </Button>
            </div>
            {searchNotice && (
              <p
                role="status"
                className="absolute left-0 right-0 top-full z-50 mt-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs text-slate-600 shadow-lg"
              >
                {searchNotice}
              </p>
            )}
          </form>

          <div ref={headerControlsRef} className="relative flex shrink-0 items-center gap-1.5 sm:gap-3">
            <div className="hidden sm:block">
              <LanguageSwitcher compact className="w-[92px]" />
            </div>
            <div className="relative">
              <Button
                type="button"
                variant="outline"
                size="icon"
                className="relative border-[#0B2342] bg-[#0B2342] text-white shadow-sm hover:border-[#0D2847] hover:bg-[#0D2847] hover:text-white"
                aria-label={t("inventory.inboxTitle")}
                aria-expanded={activeHeaderMenu === "notifications"}
                aria-controls="dashboard-notifications"
                onClick={handleNotificationsToggle}
              >
                <Bell className="h-5 w-5" />
              </Button>
              {activeHeaderMenu === "notifications" && (
                <section
                  id="dashboard-notifications"
                  aria-label={t("inventory.inboxTitle")}
                  className="absolute right-0 top-full z-50 mt-2 w-80 max-w-[calc(100vw-2rem)] overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-xl rtl:right-auto rtl:left-0"
                >
                    <div className="border-b border-slate-100 px-4 py-3">
                      <h2 className="text-sm font-semibold text-navy">
                        {t("inventory.inboxTitle")}
                      </h2>
                    </div>
                    <div className="max-h-80 overflow-y-auto p-2">
                      {!access.inventory && (
                        <p className="px-3 py-5 text-sm text-slate-500">
                          {t("dashboard.inventoryNotificationsUnavailable")}
                        </p>
                      )}
                      {access.inventory && notificationsLoading && (
                        <div role="status" className="flex items-center gap-2 px-3 py-6 text-sm text-slate-500">
                          <Loader2 className="h-4 w-4 animate-spin" />
                          {t("common.loading")}
                        </div>
                      )}
                      {access.inventory && notificationsError && (
                        <p role="alert" className="px-3 py-5 text-sm text-red-700">
                          {notificationsError}
                        </p>
                      )}
                      {access.inventory && !notificationsLoading && !notificationsError && !notifications.length && (
                        <p className="px-3 py-5 text-sm text-slate-500">
                          {t("inventory.noDeliveriesPending")}
                        </p>
                      )}
                      {access.inventory && !notificationsLoading &&
                        !notificationsError &&
                        notifications.map((notification) => (
                          <Link
                            key={notification.notification_id}
                            to={`/inventory/notifications/${notification.notification_id}`}
                            className="block rounded-xl px-3 py-3 transition-colors hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
                            onClick={() => setActiveHeaderMenu(null)}
                          >
                            <div className="flex items-center justify-between gap-3">
                              <p className="truncate text-sm font-medium text-slate-800">
                                {t("inventory.delivery")}{" "}
                                {String(notification.purchase_operation_id || "").slice(0, 8)}
                              </p>
                              <span className="shrink-0 rounded-full bg-lime/60 px-2 py-0.5 text-[10px] font-semibold capitalize text-navy">
                                {String(notification.status || "").replace(/_/g, " ")}
                              </span>
                            </div>
                            <p className="mt-1 text-xs text-slate-500">
                              {t("inventory.qtyClaimed")}: {notification.quantity_claimed}
                            </p>
                          </Link>
                        ))}
                    </div>
                    {access.inventory && (
                      <Link
                        to="/inventory"
                        className="block border-t border-slate-100 px-4 py-3 text-center text-xs font-semibold text-teal transition-colors hover:bg-slate-50 hover:text-navy"
                        onClick={() => setActiveHeaderMenu(null)}
                      >
                        {t("nav.stock")}
                      </Link>
                    )}
                  </section>
                )}
            </div>
            {user && (
              <div className="relative">
                <button
                  type="button"
                  className="flex items-center gap-2 rounded-xl p-1.5 transition-colors hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal"
                  aria-label={t("nav.profile")}
                  aria-expanded={activeHeaderMenu === "profile"}
                  aria-controls="dashboard-profile-menu"
                  onClick={() =>
                    setActiveHeaderMenu((current) =>
                      current === "profile" ? null : "profile"
                    )
                  }
                >
                  <Avatar
                    src={avatarSrc}
                    initials={initials}
                    className="h-9 w-9"
                    imageClassName="h-9 w-9"
                  />
                  <div className="hidden min-w-0 text-left md:block">
                    <p className="max-w-36 truncate text-sm font-semibold text-slate-800">
                      {displayName}
                    </p>
                    <p className="max-w-40 truncate text-[11px] text-slate-500">
                      {userDepartmentRole}
                    </p>
                  </div>
                  <ChevronDown className="hidden h-4 w-4 text-slate-500 md:block" />
                </button>
                {activeHeaderMenu === "profile" && (
                  <div
                    id="dashboard-profile-menu"
                    className="absolute right-0 top-full z-50 mt-2 w-64 rounded-2xl border border-slate-200 bg-white p-2 shadow-xl rtl:right-auto rtl:left-0"
                  >
                    <div className="border-b border-slate-100 px-3 py-2">
                      <p className="truncate text-sm font-semibold text-navy">{displayName}</p>
                      <p className="mt-0.5 truncate text-xs text-slate-500">
                        {userDepartmentRole}
                      </p>
                    </div>
                    <Link
                      to="/profile"
                      className="mt-1 flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-50 hover:text-navy"
                      onClick={() => setActiveHeaderMenu(null)}
                    >
                      <User className="h-4 w-4" />
                      {t("nav.profile")}
                    </Link>
                    <Button
                      type="button"
                      variant="ghost"
                      className="w-full justify-start gap-3 px-3 text-sm text-slate-700 hover:bg-red-50 hover:text-red-700"
                      onClick={handleLogout}
                    >
                      <LogOut className="h-4 w-4" />
                      {t("nav.logout")}
                    </Button>
                  </div>
                )}
              </div>
            )}
          </div>
        </header>

        <main className="min-w-0 bg-soft-white px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <div className="mx-auto w-full max-w-[1280px]">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}

function SidebarNavGroup({ label, links, collapsed = false }) {
  const { t } = useTranslation();

  return (
    <div>
      {!collapsed && (
        <p className="mb-2 px-3 text-[10px] font-semibold uppercase tracking-[0.16em] text-slate-500">
          {label}
        </p>
      )}
      <div className="space-y-1.5">
        {links.map(({ to, labelKey, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            title={collapsed ? t(labelKey) : undefined}
            className={(linkState) =>
              cn(navLinkClass(linkState), collapsed && "justify-center px-2")
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span className={collapsed ? "sr-only" : undefined}>
              <NavLabel labelKey={labelKey} />
            </span>
          </NavLink>
        ))}
      </div>
    </div>
  );
}

function NavLabel({ labelKey }) {
  const { t } = useTranslation();
  return <span>{t(labelKey)}</span>;
}
