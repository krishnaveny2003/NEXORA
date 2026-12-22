import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { RegisterPage } from "../pages/RegisterPage";

const mocks = vi.hoisted(() => {
  const register = vi.fn((payload) => ({ payload }));
  register.fulfilled = { match: () => false };
  return {
    clearError: () => ({ type: "auth/clearError" }),
    dispatch: vi.fn(),
    navigate: vi.fn(),
    register,
  };
});

vi.mock("react-redux", () => ({ useDispatch: () => mocks.dispatch }));
vi.mock("react-router-dom", async () => {
  const React = await import("react");
  return {
    Link: ({ children, to }) => React.createElement("a", { href: to }, children),
    useNavigate: () => mocks.navigate,
  };
});
vi.mock("react-i18next", () => ({
  useTranslation: () => ({ t: (key) => key }),
}));
vi.mock("@/modules/auth/authSlice", () => ({
  clearError: mocks.clearError,
  register: mocks.register,
}));
vi.mock("@/modules/auth/hooks/useAuth", () => ({
  useAuth: () => ({ loading: false, error: null }),
}));
vi.mock("@/shared/layouts/AuthLayout", async () => {
  const React = await import("react");
  return { AuthLayout: ({ children }) => React.createElement(React.Fragment, null, children) };
});
vi.mock("@/shared/components/Form/FormField", async () => {
  const React = await import("react");
  return {
    FormField: ({ id, label, onChange, required, type, value }) =>
      React.createElement(
        "label",
        { htmlFor: id },
        label,
        React.createElement("input", { id, onChange, required, type, value })
      ),
  };
});
vi.mock("@/shared/components/Form/SelectField", async () => {
  const React = await import("react");
  return {
    SelectField: ({ label, onValueChange, options, value }) =>
      React.createElement(
        "label",
        null,
        label,
        React.createElement(
          "select",
          {
            "aria-label": label,
            onChange: (event) => onValueChange(event.target.value),
            value,
          },
          options.map((option) =>
            React.createElement("option", { key: option.value, value: option.value }, option.label)
          )
        )
      ),
  };
});

const combinations = [
  ["sales", "manager"],
  ["sales", "employee"],
  ["production", "manager"],
  ["inventory", "employee"],
  ["purchasing", "manager"],
  ["finance", "employee"],
  ["hr", "manager"],
];

function completeRequiredFields() {
  for (const [label, value] of [
    ["auth.firstName", "Test"],
    ["auth.lastName", "User"],
    ["auth.email", "test@example.com"],
    ["auth.username", "test_user"],
    ["auth.password", "SecurePass1"],
  ]) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } });
  }
}

async function submitForm(container) {
  fireEvent.submit(container.querySelector("form"));
  await waitFor(() => expect(mocks.register).toHaveBeenCalled());
}

describe("registration department and role dropdowns", () => {
  beforeEach(() => {
    mocks.dispatch.mockResolvedValue({});
    mocks.dispatch.mockClear();
    mocks.navigate.mockClear();
    mocks.register.mockClear();
  });

  afterEach(cleanup);

  it("shows exactly the requested department and role options", () => {
    render(<RegisterPage />);

    expect(
      within(screen.getByLabelText("auth.department"))
        .getAllByRole("option")
        .map((option) => option.textContent)
    ).toEqual(["Sales", "Production", "Inventory", "Purchasing", "Finance", "HR", "Admin"]);
    expect(
      within(screen.getByLabelText("auth.role"))
        .getAllByRole("option")
        .map((option) => option.textContent)
    ).toEqual(["Manager", "Employee"]);
  });

  it.each(combinations)("submits %s + %s to the registration API", async (department, role) => {
    const { container } = render(<RegisterPage />);
    completeRequiredFields();
    fireEvent.change(screen.getByLabelText("auth.department"), { target: { value: department } });
    fireEvent.change(screen.getByLabelText("auth.role"), { target: { value: role } });

    await submitForm(container);

    expect(mocks.register.mock.calls[0][0]).toMatchObject({ department, role });
  });

  it("hides and omits the role for Admin department selection", async () => {
    const { container } = render(<RegisterPage />);
    completeRequiredFields();
    fireEvent.change(screen.getByLabelText("auth.department"), { target: { value: "admin" } });

    expect(screen.queryByLabelText("auth.role")).toBeNull();

    await submitForm(container);

    expect(mocks.register.mock.calls[0][0]).toMatchObject({ department: "admin" });
    expect(mocks.register.mock.calls[0][0]).not.toHaveProperty("role");
  });
});
