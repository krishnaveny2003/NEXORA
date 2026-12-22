import { describe, expect, it } from "vitest";
import {
  canWriteSales,
  getAnalyticsDashboardAccess,
  getModuleAccess,
  isSales,
} from "../permissions";

describe("sales permissions", () => {
  it("allows sales department", () => {
    const user = { department: "sales", role: "employee" };
    expect(isSales(user)).toBe(true);
    expect(canWriteSales(user)).toBe(true);
    expect(getModuleAccess(user).sales).toBe(true);
  });

  it("allows admin override", () => {
    const user = { department: "purchasing", role: "admin" };
    expect(canWriteSales(user)).toBe(true);
    expect(getModuleAccess(user).sales).toBe(true);
  });

  it("denies other departments", () => {
    const user = { department: "purchasing", role: "employee" };
    expect(canWriteSales(user)).toBe(false);
    expect(getModuleAccess(user).sales).toBe(false);
  });

  it("limits department analytics to managers in their own department", () => {
    const manager = { department: "sales", role: "manager" };
    const employee = { department: "sales", role: "employee" };

    expect(getAnalyticsDashboardAccess(manager)).toMatchObject({
      sales: true,
      purchase: false,
      overview: false,
      showAll: false,
    });
    expect(getAnalyticsDashboardAccess(employee)).toMatchObject({
      sales: false,
      purchase: false,
      overview: false,
      showAll: false,
    });
  });

  it.each([
    ["sales", "sales"],
    ["production", "production"],
    ["inventory", "inventory"],
    ["purchasing", "purchase"],
  ])("exposes only %s analytics to its manager", (department, accessKey) => {
    const access = getAnalyticsDashboardAccess({ department, role: "manager" });

    expect(access[accessKey]).toBe(true);
    expect(
      Object.entries(access)
        .filter(([key]) => ["sales", "production", "inventory", "purchase"].includes(key))
        .filter(([, visible]) => visible)
    ).toHaveLength(1);
  });

  it.each(["finance", "hr"])("does not invent analytics for %s", (department) => {
    const access = getAnalyticsDashboardAccess({ department, role: "manager" });

    expect(access.showAll).toBe(false);
    expect(access.overview).toBe(false);
    expect(access.sales || access.purchase || access.inventory || access.production).toBe(false);
  });

  it("allows the authorized Admin account to access system analytics", () => {
    expect(
      getAnalyticsDashboardAccess({ department: "inventory", role: "admin" })
    ).toMatchObject({
      overview: true,
      sales: true,
      purchase: true,
      inventory: true,
      production: true,
      showAll: true,
    });
  });
});
