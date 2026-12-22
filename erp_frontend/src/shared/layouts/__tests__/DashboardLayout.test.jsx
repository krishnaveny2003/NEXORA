import { useState } from "react";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { DashboardLayout } from "../DashboardLayout";
import { SearchInput } from "@/shared/components/Search/SearchInput";

const mocks = vi.hoisted(() => ({
  auth: null,
  dispatch: vi.fn(),
  fetchNotifications: vi.fn(),
}));

vi.mock("react-redux", () => ({
  useDispatch: () => mocks.dispatch,
}));

vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key) => key }),
}));

vi.mock("@/modules/auth/authSlice", () => ({
  logout: () => ({ type: "auth/logout" }),
}));

vi.mock("@/modules/auth/hooks/useAuth", () => ({
  useAuth: () => mocks.auth,
}));

vi.mock("@/modules/inventory/services/inventoryService", () => ({
  fetchNotifications: mocks.fetchNotifications,
}));

vi.mock("@/shared/components/Language/LanguageSwitcher", () => ({
  LanguageSwitcher: () => <div data-testid="language-switcher" />,
}));

vi.mock("@/shared/components/Brand/AppLogo", () => ({
  AppLogoLink: ({ to }) => <a href={to}>NEXORA</a>,
  AppLogoMark: () => <span aria-hidden="true">N</span>,
}));

vi.mock("@/shared/components/ui/avatar", () => ({
  Avatar: ({ initials }) => <span>{initials}</span>,
}));

vi.mock("@/modules/auth/utils/profileAvatar", () => ({
  getStoredAvatar: () => null,
  getUserInitials: () => "AL",
}));

function ModuleSearchHarness() {
  const [query, setQuery] = useState("");

  return (
    <SearchInput
      value={query}
      onChange={setQuery}
      onClear={() => setQuery("")}
      placeholder="Current module search"
    />
  );
}

function renderLayout(path = "/dashboard", includeSearch = false) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route element={<DashboardLayout />}>
          <Route path="*" element={includeSearch ? <ModuleSearchHarness /> : null} />
        </Route>
      </Routes>
    </MemoryRouter>
  );
}

describe("DashboardLayout", () => {
  beforeEach(() => {
    mocks.auth = {
      user: {
        user_id: "user-1",
        first_name: "Ari",
        last_name: "Lee",
        department: "sales",
        role: "manager",
      },
      access: {
        dashboard: true,
        purchase: false,
        inventory: true,
        production: false,
        sales: true,
      },
    };
    mocks.dispatch.mockClear();
    mocks.fetchNotifications.mockReset().mockResolvedValue([]);
  });

  afterEach(cleanup);

  it("preserves access-filtered sidebar navigation and supports collapse", () => {
    const { container } = renderLayout();

    expect(
      screen.getByRole("link", { name: "nav.dashboard" }).getAttribute("href")
    ).toBe("/dashboard");
    expect(
      screen.getByRole("link", { name: "nav.stock" }).getAttribute("href")
    ).toBe("/inventory");
    expect(screen.queryByRole("link", { name: "nav.purchasing" })).toBeNull();
    expect(screen.queryByRole("link", { name: "nav.users" })).toBeNull();
    expect(container.querySelector("aside").className).toContain("lg:flex");
    expect(container.querySelector("aside").className).toContain("hidden");
    expect(
      screen.getByRole("button", { name: "Open navigation" }).className
    ).toContain("lg:hidden");

    fireEvent.click(screen.getByRole("button", { name: "Collapse sidebar" }));
    expect(screen.getByRole("button", { name: "Expand sidebar" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "nav.dashboard" })).toBeTruthy();
  });

  it("navigates through existing sidebar routes", () => {
    renderLayout();

    fireEvent.click(screen.getByRole("link", { name: "nav.stock" }));

    expect(screen.getByRole("heading", { name: "nav.stock" })).toBeTruthy();
  });

  it("loads real inventory notifications and shows an empty state without an unread count", async () => {
    renderLayout();

    fireEvent.click(screen.getByRole("button", { name: "inventory.inboxTitle" }));

    expect(await screen.findByText("inventory.noDeliveriesPending")).toBeTruthy();
    expect(mocks.fetchNotifications).toHaveBeenCalledWith({
      status: "pending_validation",
      limit: 5,
    });
    expect(screen.queryByText("0")).toBeNull();
  });

  it("shows available notifications as read-only links", async () => {
    mocks.fetchNotifications.mockResolvedValue([
      {
        notification_id: "notification-1",
        purchase_operation_id: "12345678-operation",
        status: "pending_validation",
        quantity_claimed: 4,
      },
    ]);
    renderLayout();

    fireEvent.click(screen.getByRole("button", { name: "inventory.inboxTitle" }));

    const notificationLink = await screen.findByRole("link", {
      name: /inventory\.delivery 12345678/,
    });
    expect(notificationLink.getAttribute("href")).toBe(
      "/inventory/notifications/notification-1"
    );
    expect(screen.queryByRole("button", { name: "common.approve" })).toBeNull();
    expect(screen.queryByRole("button", { name: "common.reject" })).toBeNull();
  });

  it("shows a bell but withholds inventory notification data without module access", () => {
    mocks.auth.access.inventory = false;
    renderLayout();

    fireEvent.click(screen.getByRole("button", { name: "inventory.inboxTitle" }));

    expect(
      screen.getByText("dashboard.inventoryNotificationsUnavailable")
    ).toBeTruthy();
    expect(mocks.fetchNotifications).not.toHaveBeenCalled();
  });

  it("offers profile and existing logout actions in the profile dropdown", async () => {
    renderLayout();

    fireEvent.click(screen.getByRole("button", { name: "nav.profile" }));

    expect(screen.getAllByText("sales · manager").length).toBeGreaterThan(1);
    expect(
      screen.getAllByRole("link", { name: "nav.profile" }).some((link) => link.getAttribute("href") === "/profile")
    ).toBe(true);

    const logoutButtons = screen.getAllByRole("button", { name: "nav.logout" });
    fireEvent.click(logoutButtons[logoutButtons.length - 1]);
    await waitFor(() => {
      expect(mocks.dispatch).toHaveBeenCalledWith({ type: "auth/logout" });
    });
  });

  it("forwards navbar searches to the current module's existing search filter", () => {
    renderLayout("/sales", true);

    const navbarInput = screen.getByPlaceholderText("dashboard.searchPlaceholder");
    fireEvent.change(navbarInput, { target: { value: "customer order" } });
    fireEvent.click(screen.getByRole("button", { name: "common.search" }));

    expect(screen.getByRole("textbox", { name: "Current module search" }).value).toBe(
      "customer order"
    );
  });

  it("explains when the current page has no existing search filter", () => {
    renderLayout("/dashboard", true);

    const navbarInput = screen.getByPlaceholderText("dashboard.searchPlaceholder");
    fireEvent.change(navbarInput, { target: { value: "customer order" } });
    fireEvent.click(screen.getByRole("button", { name: "common.search" }));

    expect(screen.getByRole("status").textContent).toBe(
      "dashboard.searchUnavailable"
    );
    expect(screen.getByRole("textbox", { name: "Current module search" }).value).toBe(
      ""
    );
  });
});
