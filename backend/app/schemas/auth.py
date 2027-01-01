from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.identity import FormPermission


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)


class UserView(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    display_name: str
    is_admin: bool
    is_active: bool
    permissions: list[FormPermission]


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=20)


class CreateEmployeeRequest(BaseModel):
    username: str = Field(min_length=3, max_length=80, pattern=r"^[a-zA-Z0-9._-]+$")
    display_name: str = Field(min_length=1, max_length=120)
    temporary_password: str = Field(min_length=4, max_length=128)
    permissions: list[FormPermission] = Field(default_factory=list)


class UpdateEmployeeRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    is_active: bool | None = None
    permissions: list[FormPermission] | None = None


class ResetPasswordRequest(BaseModel):
    temporary_password: str = Field(min_length=4, max_length=128)


class GoogleLoginRequest(BaseModel):
    id_token: str = Field(min_length=20, max_length=16384)


class GoogleLinkRequest(GoogleLoginRequest):
    password: str = Field(min_length=1, max_length=128)
