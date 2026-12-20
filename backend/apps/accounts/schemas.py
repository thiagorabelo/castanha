from typing import Literal
from uuid import UUID

from ninja import Field, Schema


class UserOut(Schema):
    id: UUID
    name: str = Field(alias="full_name")
    email: str
    is_lab: bool
    is_management: bool
    is_active: bool


class ConfigOut(Schema):
    max_attachments: int
    max_image_pdf_bytes: int
    max_video_bytes: int
    accepted_types: list[str]
    privacy_contact: str
    email_retention_days: int
    access_refusal_retention_days: int
    ai_provider_notice: str
    login_provider: Literal["KEYCLOAK", "GOOGLE"]


class RoleGrantIn(Schema):
    user_id: UUID
