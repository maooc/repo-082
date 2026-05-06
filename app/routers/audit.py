from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_owner
from app.database import get_db
from app.models import User, AuditLog
from app.schemas import AuditLogResponse

router = APIRouter(prefix="/api/audit", tags=["Audit Logs"])

@router.get("", response_model=List[AuditLogResponse])
async def list_audit_logs(
    action: Optional[str] = Query(None, description="Filter by action type"),
    actor_id: Optional[int] = Query(None, description="Filter by actor user ID"),
    target_type: Optional[str] = Query(None, description="Filter by target type"),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db)
) -> List[AuditLogResponse]:
    query = select(AuditLog)
    
    if action:
        query = query.where(AuditLog.action == action)
    
    if actor_id is not None:
        query = query.where(AuditLog.actor_id == actor_id)
    
    if target_type:
        query = query.where(AuditLog.target_type == target_type)
    
    query = query.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    logs = list(result.scalars().all())
    
    return [AuditLogResponse.model_validate(log) for log in logs]
