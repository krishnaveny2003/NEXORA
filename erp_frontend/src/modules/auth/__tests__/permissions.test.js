import { describe, expect, it } from "vitest";
import { canWriteSales, getModuleAccess, isSales } from "../permissions";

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
});
