import enum


class Department(str, enum.Enum):
    """User department values (must match auth_service)."""

    production = "production"
    purchasing = "purchasing"
    inventory = "inventory"
    sales = "sales"


class Role(str, enum.Enum):
    """User role values (must match auth_service)."""

    employee = "employee"
    manager = "manager"
    admin = "admin"
