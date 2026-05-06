import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user, require_owner
from app.database import get_db
from app.models import User, Grant, GrantStatus, DataAsset
from app.schemas import GrantResponse
from app.services import get_field_id_to_name_map

router = APIRouter(prefix="/api/grants", tags=["Grants"])

@router.get("", response_model=List[GrantResponse])
async def list_grants(
    user_id: Optional[int] = Query(None, description="Filter by user ID"),
    asset_id: Optional[int] = Query(None, description="Filter by asset ID"),
    status: Optional[str] = Query(None, description="Filter by status: active, revoked, expired"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[GrantResponse]:
    query = select(Grant).options(
        selectinload(Grant.user),
        selectinload(Grant.asset)
    )
    
    if user_id is not None:
        query = query.where(Grant.user_id == user_id)
    
    if asset_id is not None:
        query = query.where(Grant.asset_id == asset_id)
    
    if status:
        try:
            status_enum = GrantStatus(status.lower())
            query = query.where(Grant.status == status_enum)
        except ValueError:
            pass
    
    query = query.order_by(Grant.created_at.desc())
    result = await db.execute(query)
    grants = list(result.scalars().unique().all())
    
    response_list = []
    for grant in grants:
        field_ids = json.loads(grant.field_ids_json)
        field_id_map = await get_field_id_to_name_map(db, field_ids)
        
        resp = GrantResponse.model_validate(grant)
        resp.user_name = grant.user.username if grant.user else None
        resp.asset_name = grant.asset.name if grant.asset else None
        resp.field_names = [field_id_map.get(fid, "") for fid in field_ids]
        response_list.append(resp)
    
    return response_list
