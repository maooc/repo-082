import json
from datetime import datetime
from typing import List, Optional
from sqlalchemy import select, update, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    User, DataAsset, AssetField, AccessRequest, Grant, AuditLog,
    RequestStatus, GrantStatus
)

async def log_audit(
    db: AsyncSession,
    action: str,
    actor: Optional[User] = None,
    target_type: Optional[str] = None,
    target_id: Optional[int] = None,
    details: Optional[dict] = None
) -> AuditLog:
    audit = AuditLog(
        action=action,
        actor_id=actor.id if actor else None,
        actor_name=actor.username if actor else None,
        target_type=target_type,
        target_id=target_id,
        details_json=json.dumps(details) if details else None
    )
    db.add(audit)
    await db.commit()
    await db.refresh(audit)
    return audit

async def get_fields_by_ids(db: AsyncSession, field_ids: List[int]) -> List[AssetField]:
    result = await db.execute(select(AssetField).where(AssetField.id.in_(field_ids)))
    return list(result.scalars().all())

async def get_field_id_to_name_map(db: AsyncSession, field_ids: List[int]) -> dict:
    if not field_ids:
        return {}
    fields = await get_fields_by_ids(db, field_ids)
    return {f.id: f.field_name for f in fields}

async def approve_request(
    db: AsyncSession,
    request: AccessRequest,
    reviewer: User,
    comment: Optional[str] = None
) -> tuple[AccessRequest, Grant]:
    request.status = RequestStatus.APPROVED
    request.review_comment = comment
    request.reviewed_at = datetime.utcnow()

    grant = Grant(
        user_id=request.requester_id,
        asset_id=request.asset_id,
        access_request_id=request.id,
        field_ids_json=request.field_ids_json,
        status=GrantStatus.ACTIVE,
        valid_from=request.valid_from,
        valid_to=request.valid_to
    )
    
    db.add(request)
    db.add(grant)
    
    await db.commit()
    await db.refresh(request)
    await db.refresh(grant)
    
    await log_audit(
        db,
        action="request_approved",
        actor=reviewer,
        target_type="access_request",
        target_id=request.id,
        details={"requester_id": request.requester_id, "grant_id": grant.id}
    )
    
    return request, grant

async def reject_request(
    db: AsyncSession,
    request: AccessRequest,
    reviewer: User,
    comment: Optional[str] = None
) -> AccessRequest:
    request.status = RequestStatus.REJECTED
    request.review_comment = comment
    request.reviewed_at = datetime.utcnow()
    
    db.add(request)
    await db.commit()
    await db.refresh(request)
    
    await log_audit(
        db,
        action="request_rejected",
        actor=reviewer,
        target_type="access_request",
        target_id=request.id,
        details={"requester_id": request.requester_id, "comment": comment}
    )
    
    return request

async def revoke_expired_grants(db: AsyncSession, force_check: bool = False) -> int:
    now = datetime.utcnow()
    query = select(Grant).where(
        and_(
            Grant.status == GrantStatus.ACTIVE,
            Grant.valid_to < now
        )
    )
    result = await db.execute(query)
    expired_grants = list(result.scalars().all())
    
    revoked_count = 0
    for grant in expired_grants:
        grant.status = GrantStatus.REVOKED
        grant.revoked_at = now
        grant.revocation_reason = "Automatically revoked due to expiration"
        revoked_count += 1
        
        await log_audit(
            db,
            action="grant_expired_revoked",
            target_type="grant",
            target_id=grant.id,
            details={"user_id": grant.user_id, "asset_id": grant.asset_id}
        )
    
    if revoked_count > 0:
        await db.commit()
    
    return revoked_count

async def revoke_grant_manually(
    db: AsyncSession,
    grant: Grant,
    actor: User,
    reason: str = "Manually revoked"
) -> Grant:
    grant.status = GrantStatus.REVOKED
    grant.revoked_at = datetime.utcnow()
    grant.revocation_reason = reason
    
    db.add(grant)
    await db.commit()
    await db.refresh(grant)
    
    await log_audit(
        db,
        action="grant_manually_revoked",
        actor=actor,
        target_type="grant",
        target_id=grant.id,
        details={"user_id": grant.user_id, "reason": reason}
    )
    
    return grant
