from datetime import datetime

from pydantic import BaseModel, EmailStr


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    password_confirmation: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserRegisterVerify(BaseModel):
    email: EmailStr
    otp: str


class UserLoginVerify(BaseModel):
    email: EmailStr
    otp: str


class UserOut(BaseModel):
    id: str
    name: str
    email: EmailStr
    created_at: datetime
