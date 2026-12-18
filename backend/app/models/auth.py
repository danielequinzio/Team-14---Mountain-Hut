from pydantic import EmailStr
from sqlmodel import Field, SQLModel


class RegisterRequest(SQLModel):
    name: str = Field(min_length=1)
    surname: str = Field(min_length=1)
    email: EmailStr
    mobile_number: str = Field(min_length=1)
    notes: str | None = None
    emergency_contact: str = Field(min_length=1)  # required for every hiker with an account
    password: str = Field(min_length=8)


class LoginRequest(SQLModel):
    email: EmailStr
    password: str


class ResetPasswordRequest(SQLModel):
    token: str = Field(min_length=1)
    new_password: str = Field(min_length=8)  # same rule as at registration


class ChangePasswordRequest(SQLModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=8)  # same rule as at registration


class RegisterRequestEmployee(SQLModel):
    name: str = Field(min_length=1)
    surname: str = Field(min_length=1)
    email: EmailStr
    mobile_number: str = Field(min_length=1)
    notes: str | None = None
    emergency_contact: str = Field(min_length=1)  # required for every hiker with an account

