/** Frontend RBAC mirrors docs/services_flow/rbac.md (API is source of truth). */

export function isPurchasing(user) {
  return user?.department === "purchasing";
}

export function isInventory(user) {
  return user?.department === "inventory";
}

export function isProduction(user) {
  return user?.department === "production";
}

export function isSales(user) {
  return user?.department === "sales";
}

export function isAdmin(user) {
  return user?.role === "admin";
}

export function isManager(user) {
  return user?.role === "manager";
}

/** CEO / admin bypasses department checks on every service. */
export function hasAdminOverride(user) {
  return isAdmin(user);
}

/** Full purchase module (all endpoints). */
export function canWritePurchase(user) {
  return hasAdminOverride(user) || isPurchasing(user);
}

/** GET /raw-materials list, search, and by-id on purchase service. */
export function canListRawMaterials(user) {
  return (
    hasAdminOverride(user) ||
    isPurchasing(user) ||
    (isInventory(user) && isManager(user))
  );
}

/** Nav / legacy alias for full purchase access. */
export function canAccessPurchase(user) {
  return canWritePurchase(user);
}

/** Full inventory writes and non-list endpoints. */
export function canWriteInventory(user) {
  return hasAdminOverride(user) || isInventory(user);
}

/** GET /inventory and GET /inventory/history (read-only list endpoints). */
export function canListAllInventory(user) {
  return (
    hasAdminOverride(user) ||
    isInventory(user) ||
    isProduction(user) ||
    (isPurchasing(user) && isManager(user))
  );
}

/** @deprecated Use canWriteInventory */
export function canAccessInventory(user) {
  return canWriteInventory(user);
}

/** Full production module. */
export function canWriteProduction(user) {
  return hasAdminOverride(user) || isProduction(user);
}

/** Nav / legacy alias */
export function canAccessProduction(user) {
  return canWriteProduction(user);
}

/** Full sales module. */
export function canWriteSales(user) {
  return hasAdminOverride(user) || isSales(user);
}

/** Nav / legacy alias */
export function canAccessSales(user) {
  return canWriteSales(user);
}

/**
 * Sidebar and route flags.
 * `*Full` = write access to that module; without Full, user may have read-only cross-access.
 */
export function getModuleAccess(user) {
  const purchaseFull = canWritePurchase(user);
  const inventoryFull = canWriteInventory(user);

  return {
    purchase: purchaseFull || canListRawMaterials(user),
    purchaseFull,
    inventory: inventoryFull || canListAllInventory(user),
    inventoryFull,
    production: canWriteProduction(user),
    sales: canWriteSales(user),
    dashboard: Boolean(user),
  };
}

/** Which analytics dashboards the user may view (admin sees all). */
export function getAnalyticsDashboardAccess(user) {
  const admin = isAdmin(user);
  const departmentManager = user?.role === "manager";

  return {
    overview: admin,
    sales: admin || (departmentManager && isSales(user)),
    purchase: admin || (departmentManager && isPurchasing(user)),
    inventory: admin || (departmentManager && isInventory(user)),
    production: admin || (departmentManager && isProduction(user)),
    showAll: admin,
  };
}
