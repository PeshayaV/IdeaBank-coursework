from datetime import datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    model_validator,
)


class RoleRead(BaseModel):
    role_id: int
    name: str
    description: str | None

    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr

    model_config = ConfigDict(str_strip_whitespace=True)


class UserRead(BaseModel):
    user_id: int
    full_name: str
    email: EmailStr
    role_id: int

    model_config = ConfigDict(from_attributes=True)


class InitiativeCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    description: str = Field(min_length=1)
    expected_result: str | None = None
    initiative_type: Literal["DISCUSSION", "PROPOSAL"]
    author_id: int = Field(gt=0)

    model_config = ConfigDict(str_strip_whitespace=True)

    @model_validator(mode="after")
    def proposal_requires_expected_result(self):
        if self.initiative_type == "PROPOSAL" and not self.expected_result:
            raise ValueError("Для предложения укажи ожидаемый результат.")
        return self


class InitiativeRead(BaseModel):
    initiative_id: int
    title: str
    description: str
    expected_result: str | None
    created_at: datetime
    initiative_type: str
    current_status: str
    author_id: int

    model_config = ConfigDict(from_attributes=True)


class InitiativeTypeUpdate(BaseModel):
    initiative_type: Literal["DISCUSSION", "PROPOSAL"]
    changed_by_user_id: int = Field(gt=0)
    expected_result: str | None = None

    model_config = ConfigDict(str_strip_whitespace=True)


class InitiativeChangeRead(BaseModel):
    change_id: int
    initiative_id: int
    changed_by_user_id: int
    change_kind: str
    old_value: str
    new_value: str
    changed_at: datetime

    model_config = ConfigDict(from_attributes=True)
class StatusUpdate(BaseModel):
    status: Literal["рассматривается", "сделано", "отклонено"]
    changed_by_user_id: int = Field(gt=0)
class MessageCreate(BaseModel):
    text: str = Field(min_length=1)
    sender_id: int = Field(gt=0)

    model_config = ConfigDict(str_strip_whitespace=True)


class MessageRead(BaseModel):
    message_id: int
    text: str
    sent_at: datetime
    initiative_id: int
    sender_id: int

    model_config = ConfigDict(from_attributes=True)