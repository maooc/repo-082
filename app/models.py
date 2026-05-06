from datetime import datetime
from typing import List, Optional
import enum

from sqlalchemy import String, Text, DateTime, ForeignKey, Enum, Boolean, Date
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

class UserRole(str, enum.Enum):
    ANALYST = "analyst"
    OWNER = "owner"
    ADMIN = "admin"

class RequestStatus(str, enum.Enum):
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"

class GrantStatus(str, enum.Enum):
    ACTIVE = "active"
    REVOKED = "revoked"
    EXPIRED = "expired"

class FieldSensitivity(str, enum.Enum):
    NORMAL = "normal"
    SENSITIVE = "sensitive"

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(200), nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(100), nullable=True)
    role: Mapped[UserRole] = mapped_column(Enum(UserRole), default=UserRole.ANALYST, nullable=False)
    department: Mapped[str] = mapped_column(String(100), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    access_requests: Mapped[List["AccessRequest"]] = relationship("AccessRequest", back_populates="requester")
    owned_assets: Mapped[List["DataAsset"]] = relationship("DataAsset", back_populates="owner")
    grants: Mapped[List["Grant"]] = relationship("Grant", back_populates="user")

class DataAsset(Base):
    __tablename__ = "data_assets"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    qualified_name: Mapped[str] = mapped_column(String(500), unique=True, index=True, nullable=False)
    asset_type: Mapped[str] = mapped_column(String(50), default="table", nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    database_name: Mapped[str] = mapped_column(String(100), nullable=False)
    schema_name: Mapped[str] = mapped_column(String(100), nullable=True)
    table_name: Mapped[str] = mapped_column(String(200), nullable=False)
    data_domain: Mapped[str] = mapped_column(String(100), nullable=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    owner: Mapped["User"] = relationship("User", back_populates="owned_assets")
    fields: Mapped[List["AssetField"]] = relationship("AssetField", back_populates="asset", cascade="all, delete-orphan")
    access_requests: Mapped[List["AccessRequest"]] = relationship("AccessRequest", back_populates="asset")
    grants: Mapped[List["Grant"]] = relationship("Grant", back_populates="asset")

class AssetField(Base):
    __tablename__ = "asset_fields"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    asset_id: Mapped[int] = mapped_column(ForeignKey("data_assets.id"), nullable=False)
    field_name: Mapped[str] = mapped_column(String(200), nullable=False)
    field_type: Mapped[str] = mapped_column(String(100), nullable=True)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    sensitivity: Mapped[FieldSensitivity] = mapped_column(Enum(FieldSensitivity), default=FieldSensitivity.NORMAL, nullable=False)
    is_primary_key: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    sort_order: Mapped[int] = mapped_column(default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    asset: Mapped["DataAsset"] = relationship("DataAsset", back_populates="fields")

class AccessRequest(Base):
    __tablename__ = "access_requests"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    requester_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    asset_id: Mapped[int] = mapped_column(ForeignKey("data_assets.id"), nullable=False)
    status: Mapped[RequestStatus] = mapped_column(Enum(RequestStatus), default=RequestStatus.SUBMITTED, nullable=False)
    purpose: Mapped[str] = mapped_column(Text, nullable=False)
    field_ids_json: Mapped[str] = mapped_column(Text, nullable=False)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_to: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    review_comment: Mapped[str] = mapped_column(Text, nullable=True)
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    requester: Mapped["User"] = relationship("User", back_populates="access_requests")
    asset: Mapped["DataAsset"] = relationship("DataAsset", back_populates="access_requests")
    grants: Mapped[List["Grant"]] = relationship("Grant", back_populates="access_request")

class Grant(Base):
    __tablename__ = "grants"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    asset_id: Mapped[int] = mapped_column(ForeignKey("data_assets.id"), nullable=False)
    access_request_id: Mapped[int] = mapped_column(ForeignKey("access_requests.id"), nullable=True)
    field_ids_json: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[GrantStatus] = mapped_column(Enum(GrantStatus), default=GrantStatus.ACTIVE, nullable=False)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_to: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=True)
    revocation_reason: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    user: Mapped["User"] = relationship("User", back_populates="grants")
    asset: Mapped["DataAsset"] = relationship("DataAsset", back_populates="grants")
    access_request: Mapped["AccessRequest"] = relationship("AccessRequest", back_populates="grants")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=True)
    actor_name: Mapped[str] = mapped_column(String(100), nullable=True)
    target_type: Mapped[str] = mapped_column(String(100), nullable=True)
    target_id: Mapped[int] = mapped_column(nullable=True)
    details_json: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
