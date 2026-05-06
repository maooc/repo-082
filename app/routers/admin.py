from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_admin, get_current_user
from app.database import get_db, AsyncSessionLocal
from app.models import User, DataAsset, AccessRequest, Grant, AuditLog, UserRole
from app.schemas import SeedCheckResponse
from app.services import revoke_expired_grants

router = APIRouter(prefix="/api/admin", tags=["Admin"])

@router.get("/seed-check", response_model=SeedCheckResponse)
async def seed_check(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> SeedCheckResponse:
    user_count = await db.execute(select(func.count(User.id)))
    
    asset_count = await db.execute(select(func.count(DataAsset.id)))
    
    field_count = await db.execute(select(func.count("*")).select_from(DataAsset.__table__.join(
        DataAsset.fields.property.mapper.class_,
        DataAsset.id == DataAsset.fields.property.mapper.class_.asset_id
    ))) if hasattr(DataAsset, 'fields') else (0,)
    
    from app.models import AssetField
    field_count_result = await db.execute(select(func.count(AssetField.id)))
    
    request_count = await db.execute(select(func.count(AccessRequest.id)))
    grant_count = await db.execute(select(func.count(Grant.id)))
    audit_count = await db.execute(select(func.count(AuditLog.id)))
    
    analyst_check = await db.execute(select(User.id).where(User.role == UserRole.ANALYST).limit(1))
    has_analyst = analyst_check.scalar_one_or_none() is not None
    
    owner_check = await db.execute(select(User.id).where(User.role == UserRole.OWNER).limit(1))
    has_owner = owner_check.scalar_one_or_none() is not None
    
    insurance_check = await db.execute(
        select(DataAsset.id).where(
            (DataAsset.data_domain == "insurance") | 
            (DataAsset.name.ilike("%policy%")) |
            (DataAsset.name.ilike("%claim%"))
        ).limit(1)
    )
    has_insurance = insurance_check.scalar_one_or_none() is not None
    
    return SeedCheckResponse(
        users=user_count.scalar_one(),
        data_assets=asset_count.scalar_one(),
        asset_fields=field_count_result.scalar_one(),
        access_requests=request_count.scalar_one(),
        grants=grant_count.scalar_one(),
        audit_logs=audit_count.scalar_one(),
        has_analyst_user=has_analyst,
        has_owner_user=has_owner,
        has_insurance_assets=has_insurance
    )

@router.post("/trigger-revocation")
async def trigger_expiration_revocation(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
) -> dict:
    revoked_count = await revoke_expired_grants(db, force_check=True)
    return {
        "message": "Revocation check completed",
        "revoked_grants_count": revoked_count
    }
