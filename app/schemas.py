from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator
import json

from app.models import UserRole, RequestStatus, GrantStatus, FieldSensitivity

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserBase(BaseModel):
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    role: UserRole = UserRole.ANALYST
    department: Optional[str] = None

class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

class UserCreate(UserBase):
    password: str

class DataAssetBase(BaseModel):
    name: str
    qualified_name: str
    asset_type: str = "table"
    description: Optional[str] = None
    database_name: str
    schema_name: Optional[str] = None
    table_name: str
    data_domain: Optional[str] = None

class DataAssetResponse(DataAssetBase):
    id: int
    owner_id: int
    owner_name: Optional[str] = None
    total_fields: int = 0
    sensitive_fields: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class AssetFieldBase(BaseModel):
    field_name: str
    field_type: Optional[str] = None
    description: Optional[str] = None
    sensitivity: FieldSensitivity = FieldSensitivity.NORMAL
    is_primary_key: bool = False
    sort_order: int = 0

class AssetFieldResponse(AssetFieldBase):
    id: int
    asset_id: int
    created_at: datetime

    class Config:
        from_attributes = True

class AccessRequestBase(BaseModel):
    asset_id: int
    purpose: str
    field_ids: List[int]
    valid_from: datetime
    valid_to: datetime

class AccessRequestCreate(AccessRequestBase):
    pass

class AccessRequestResponse(BaseModel):
    id: int
    requester_id: int
    requester_name: Optional[str] = None
    asset_id: int
    asset_name: Optional[str] = None
    status: RequestStatus
    purpose: str
    field_ids: List[int] = []
    field_names: List[str] = []
    valid_from: datetime
    valid_to: datetime
    review_comment: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    @field_validator('field_ids', mode='before')
    @classmethod
    def parse_field_ids(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

    class Config:
        from_attributes = True

class ApprovalRequest(BaseModel):
    approved: bool
    comment: Optional[str] = None

class GrantBase(BaseModel):
    pass

class GrantResponse(BaseModel):
    id: int
    user_id: int
    user_name: Optional[str] = None
    asset_id: int
    asset_name: Optional[str] = None
    access_request_id: Optional[int] = None
    field_ids: List[int] = []
    field_names: List[str] = []
    status: GrantStatus
    valid_from: datetime
    valid_to: datetime
    revoked_at: Optional[datetime] = None
    revocation_reason: Optional[str] = None
    created_at: datetime

    @field_validator('field_ids', mode='before')
    @classmethod
    def parse_field_ids(cls, v):
        if isinstance(v, str):
            return json.loads(v)
        return v

    class Config:
        from_attributes = True

class AuditLogBase(BaseModel):
    action: str
    actor_id: Optional[int] = None
    actor_name: Optional[str] = None
    target_type: Optional[str] = None
    target_id: Optional[int] = None
    details: Optional[dict] = None

class AuditLogResponse(BaseModel):
    id: int
    action: str
    actor_id: Optional[int]
    actor_name: Optional[str]
    target_type: Optional[str]
    target_id: Optional[int]
    details_json: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class SeedCheckResponse(BaseModel):
    users: int = 0
    data_assets: int = 0
    asset_fields: int = 0
    access_requests: int = 0
    grants: int = 0
    audit_logs: int = 0
    has_analyst_user: bool = False
    has_owner_user: bool = False
    has_insurance_assets: bool = False
