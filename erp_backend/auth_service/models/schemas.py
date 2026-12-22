from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from models.orm import Department, Role


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: UUID
    first_name: str
    last_name: str
    email: str
    username: str
    department: Department
    role: Role
    is_active: bool = True


class SignUpRequest(BaseModel):
    first_name: str = Field(..., max_length=255)
    last_name: str = Field(..., max_length=255)
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    department: Department
    role: Role = Role.employee

    @model_validator(mode="after")
    def reject_admin_registration(self):
        if self.department is Department.admin:
            raise ValueError("Admin department is not available for public registration")
        if self.role is Role.admin:
            raise ValueError("Admin role assignment is not available for public registration")
        return self


class SignInRequest(BaseModel):
    username: str = Field(..., description="Username or email")
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class ChangeUsernameRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=255)


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1, max_length=128)
    new_password: str = Field(..., min_length=8, max_length=128)


class ChangeRoleRequest(BaseModel):
    role: Role


class ChangeDepartmentRequest(BaseModel):
    department: Department


class ChangeNameRequest(BaseModel):
    first_name: str | None = Field(default=None, max_length=255)
    last_name: str | None = Field(default=None, max_length=255)


class AdminCreateUserRequest(BaseModel):
    first_name: str = Field(..., max_length=255)
    last_name: str = Field(..., max_length=255)
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    department: Department
    role: Role = Role.employee

    @model_validator(mode="after")
    def require_admin_role_for_admin_department(self):
        if self.department is Department.admin and self.role is not Role.admin:
            raise ValueError("Admin department requires the Admin role")
        return self


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(..., min_length=8, max_length=128)
