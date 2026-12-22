import { Link } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { useAuth } from "@/modules/auth/hooks/useAuth";
import { getAnalyticsDashboardAccess } from "@/modules/auth/permissions";
import { AdminOverviewSection } from "@/modules/dashboard/components/sections/AdminOverviewSection";
import { DataFreshnessBar } from "@/modules/dashboard/components/DataFreshnessBar";
import { InventoryAnalyticsSection } from "@/modules/dashboard/components/sections/InventoryAnalyticsSection";
import { ProductionAnalyticsSection } from "@/modules/dashboard/components/sections/ProductionAnalyticsSection";
import { PurchaseAnalyticsSection } from "@/modules/dashboard/components/sections/PurchaseAnalyticsSection";
import { SalesAnalyticsSection } from "@/modules/dashboard/components/sections/SalesAnalyticsSection";
import { Card, CardDescription, CardHeader, CardTitle } from "@/shared/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/shared/components/ui/tabs";
import { ArrowRight, Factory, Package, ShoppingCart, Warehouse } from "lucide-react";

const MODULE_LINKS = [
  {
    key: "purchase",
    to: "/purchase",
    labelKey: "nav.purchasing",
    descKey: "dashboard.purchasingDesc",
    icon: Package,
    flag: "purchase",
  },
  {
    key: "inventory",
    to: "/inventory",
    labelKey: "nav.stock",
    descKey: "dashboard.stockDesc",
    icon: Warehouse,
    flag: "inventory",
  },
  {
    key: "production",
    to: "/production",
    labelKey: "nav.production",
    descKey: "dashboard.productionDesc",
    icon: Factory,
    flag: "production",
  },
  {
    key: "sales",
    to: "/sales",
    labelKey: "nav.sales",
    descKey: "dashboard.salesDesc",
    icon: ShoppingCart,
    flag: "sales",
  },
];

const ADMIN_TABS = [
  { value: "overview", labelKey: "dashboard.atAGlance", show: (access) => access.overview },
  { value: "sales", labelKey: "nav.sales", show: (access) => access.sales },
  { value: "purchase", labelKey: "nav.purchasing", show: (access) => access.purchase },
  { value: "inventory", labelKey: "nav.stock", show: (access) => access.inventory },
  { value: "production", labelKey: "nav.production", show: (access) => access.production },
];

function renderSection(tab, analyticsAccess) {
  switch (tab) {
    case "overview":
      return analyticsAccess.overview ? <AdminOverviewSection /> : null;
    case "sales":
      return analyticsAccess.sales ? <SalesAnalyticsSection /> : null;
    case "purchase":
      return analyticsAccess.purchase ? <PurchaseAnalyticsSection /> : null;
    case "inventory":
      return analyticsAccess.inventory ? <InventoryAnalyticsSection /> : null;
    case "production":
      return analyticsAccess.production ? <ProductionAnalyticsSection /> : null;
    default:
      return null;
  }
}

function DepartmentDashboard({ analyticsAccess }) {
  if (analyticsAccess.sales) return <SalesAnalyticsSection />;
  if (analyticsAccess.purchase) return <PurchaseAnalyticsSection />;
  if (analyticsAccess.inventory) return <InventoryAnalyticsSection />;
  if (analyticsAccess.production) return <ProductionAnalyticsSection />;
  return null;
}

function roleLabel(user) {
  if (!user) return "";
  const dept = user.department ? String(user.department) : "";
  const role = user.role ? String(user.role) : "";
  const parts = [dept, role].filter(Boolean);
  return parts.map((p) => p.charAt(0).toUpperCase() + p.slice(1)).join(" · ");
}

/** Home dashboard — business figures in plain language. */
export function DashboardPage() {
  const { t } = useTranslation();
  const { user, access } = useAuth();
  const analyticsAccess = getAnalyticsDashboardAccess(user);
  const visibleTabs = ADMIN_TABS.filter((tab) => tab.show(analyticsAccess));
  const hasAnalytics =
    analyticsAccess.overview ||
    analyticsAccess.sales ||
    analyticsAccess.purchase ||
    analyticsAccess.inventory ||
    analyticsAccess.production;
  let emptyDashboardMessage = t("common.emptyDefault");
  if (user?.role === "employee") {
    emptyDashboardMessage = "Personal tasks and activity are not available from the current APIs.";
  } else if (user?.role === "manager") {
    emptyDashboardMessage = "Department analytics are not available from the current APIs.";
  }

  return (
    <div className="space-y-6">
      <header className="flex flex-col gap-4 border-b border-slate-200/80 pb-5 sm:flex-row sm:items-end sm:justify-between">
        <div className="space-y-1">
          <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
            {user?.first_name
              ? t("dashboard.helloName", { name: user.first_name })
              : t("dashboard.hello")}
          </h1>
          <p className="text-sm text-muted-foreground">
            {roleLabel(user)
              ? `${roleLabel(user)} · ${t("dashboard.howBusiness")}`
              : t("dashboard.howBusiness")}
          </p>
        </div>
        {analyticsAccess.overview ? <DataFreshnessBar /> : null}
      </header>

      {hasAnalytics ? (
        analyticsAccess.showAll ? (
          <Tabs defaultValue={visibleTabs[0]?.value ?? "overview"} className="space-y-6">
            <TabsList className="flex h-auto w-full flex-wrap justify-start gap-1 rounded-lg bg-muted/50 p-1.5">
              {visibleTabs.map((tab) => (
                <TabsTrigger
                  key={tab.value}
                  value={tab.value}
                  className="rounded-md px-3 py-2 text-sm data-[state=active]:shadow-sm"
                >
                  {t(tab.labelKey)}
                </TabsTrigger>
              ))}
            </TabsList>
            {visibleTabs.map((tab) => (
              <TabsContent key={tab.value} value={tab.value} className="mt-0 outline-none">
                {renderSection(tab.value, analyticsAccess)}
              </TabsContent>
            ))}
          </Tabs>
        ) : (
          <DepartmentDashboard analyticsAccess={analyticsAccess} />
        )
      ) : (
        <p className="rounded-lg border border-dashed bg-muted/30 px-4 py-8 text-center text-sm text-muted-foreground">
          {emptyDashboardMessage}
        </p>
      )}

      {user?.role === "manager" && hasAnalytics ? (
        <section className="rounded-lg border border-dashed bg-muted/30 px-4 py-5">
          <h2 className="text-sm font-medium">Team activity</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Team activity is not available from the current APIs.
          </p>
        </section>
      ) : null}

      <section className="space-y-3">
        <h2 className="text-sm font-medium text-muted-foreground">{t("dashboard.goToWork")}</h2>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {MODULE_LINKS.filter((m) => access[m.flag]).map(({ to, labelKey, descKey, icon: Icon }) => (
            <Link key={to} to={to} className="group">
              <Card className="h-full border-border/80 shadow-none transition-colors group-hover:border-primary/40 group-hover:bg-muted/30">
                <CardHeader className="space-y-3 pb-4">
                  <div className="flex items-center justify-between">
                    <Icon className="h-6 w-6 text-primary" aria-hidden />
                    <ArrowRight className="h-4 w-4 text-muted-foreground opacity-0 transition-opacity group-hover:opacity-100 rtl:rotate-180" />
                  </div>
                  <div>
                    <CardTitle className="text-base">{t(labelKey)}</CardTitle>
                    <CardDescription className="mt-1 leading-relaxed">{t(descKey)}</CardDescription>
                  </div>
                </CardHeader>
              </Card>
            </Link>
          ))}
        </div>
      </section>
    </div>
  );
}
