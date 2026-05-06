import json
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user, require_owner
from app.database import get_db
from app.models import User, DataAsset, AccessRequest, RequestStatus, AssetField
from app.schemas import AccessRequestCreate, AccessRequestResponse, ApprovalRequest
from app.services import approve_request, reject_request, log_audit, get_field_id_to_name_map

router = APIRouter(prefix="/api/requests", tags=["Access Requests"])

@router.post("", response_model=AccessRequestResponse, status_code=201)
async def submit_access_request(
    data: AccessRequestCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> AccessRequestResponse:
    result = await db.execute(select(DataAsset).where(DataAsset.id == data.asset_id))
    asset = result.scalar_one_or_none()
    
    if not asset:
        raise HTTPException(status_code=404, detail="Data asset not found")
    
    if data.valid_to <= data.valid_from:
        raise HTTPException(status_code=400, detail="valid_to must be after valid_from")
    
    field_ids_str = json.dumps(data.field_ids)
    
    request = AccessRequest(
        requester_id=current_user.id,
        asset_id=data.asset_id,
        status=RequestStatus.SUBMITTED,
        purpose=data.purpose,
        field_ids_json=field_ids_str,
        valid_from=data.valid_from,
        valid_to=data.valid_to
    )
    
    db.add(request)
    await db.commit()
    await db.refresh(request)
    
    await log_audit(
        db,
        action="request_submitted",
        actor=current_user,
        target_type="access_request",
        target_id=request.id,
        details={"asset_id": data.asset_id, "field_count": len(data.field_ids)}
    )
    
    field_id_map = await get_field_id_to_name_map(db, data.field_ids)
    response = AccessRequestResponse.model_validate(request)
    response.requester_name = current_user.username
    response.asset_name = asset.name
    response.field_names = [field_id_map.get(fid, "") for fid in data.field_ids]
    
    return response

@router.get("/my", response_model=List[AccessRequestResponse])
async def list_my_requests(
    status: Optional[str] = Query(None, description="Filter by status: submitted, approved, rejected"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[AccessRequestResponse]:
    query = select(AccessRequest).options(
        selectinload(AccessRequest.asset),
        selectinload(AccessRequest.requester)
    ).where(AccessRequest.requester_id == current_user.id)
    
    if status:
        try:
            status_enum = RequestStatus(status.lower())
            query = query.where(AccessRequest.status == status_enum)
        except ValueError:
            pass
    
    query = query.order_by(AccessRequest.created_at.desc())
    result = await db.execute(query)
    requests = list(result.scalars().unique().all())
    
    response_list = []
    for req in requests:
        field_ids = json.loads(req.field_ids_json)
        field_id_map = await get_field_id_to_name_map(db, field_ids)
        
        resp = AccessRequestResponse.model_validate(req)
        resp.requester_name = req.requester.username if req.requester else None
        resp.asset_name = req.asset.name if req.asset else None
        resp.field_names = [field_id_map.get(fid, "") for fid in field_ids]
        response_list.append(resp)
    
    return response_list

@router.get("/pending", response_model=List[AccessRequestResponse])
async def list_pending_approvals(
    current_user: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db)
) -> List[AccessRequestResponse]:
    query = select(AccessRequest).options(
        selectinload(AccessRequest.asset),
        selectinload(AccessRequest.requester)
    ).join(
        DataAsset, AccessRequest.asset_id == DataAsset.id
    ).where(
        AccessRequest.status == RequestStatus.SUBMITTED,
        DataAsset.owner_id == current_user.id
    )
    
    query = query.order_by(AccessRequest.created_at.desc())
    result = await db.execute(query)
    requests = list(result.scalars().unique().all())
    
    response_list = []
    for req in requests:
        field_ids = json.loads(req.field_ids_json)
        field_id_map = await get_field_id_to_name_map(db, field_ids)
        
        resp = AccessRequestResponse.model_validate(req)
        resp.requester_name = req.requester.username if req.requester else None
        resp.asset_name = req.asset.name if req.asset else None
        resp.field_names = [field_id_map.get(fid, "") for fid in field_ids]
        response_list.append(resp)
    
    return response_list

@router.post("/{request_id}/approve", response_model=AccessRequestResponse)
async def approve_access_request(
    request_id: int,
    data: ApprovalRequest,
    current_user: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db)
) -> AccessRequestResponse:
    query = select(AccessRequest).options(
        selectinload(AccessRequest.asset),
        selectinload(AccessRequest.requester)
    ).where(AccessRequest.id == request_id)
    result = await db.execute(query)
    request = result.scalar_one_or_none()
    
    if not request:
        raise HTTPException(status_code=404, detail="Access request not found")
    
    if request.status != RequestStatus.SUBMITTED:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot review. Request status is {request.status.value}"
        )
    
    if request.asset.owner_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You are not the owner of this data asset. Only the data domain responsible person can approve this request."
        )
    
    if data.approved:
        updated_request, _ = await approve_request(db, request, current_user, data.comment)
    else:
        updated_request = await reject_request(db, request, current_user, data.comment)
    
    await db.refresh(updated_request)
    await db.refresh(updated_request.asset)
    await db.refresh(updated_request.requester)
    
    field_ids = json.loads(updated_request.field_ids_json)
    field_id_map = await get_field_id_to_name_map(db, field_ids)
    
    resp = AccessRequestResponse.model_validate(updated_request)
    resp.requester_name = updated_request.requester.username if updated_request.requester else None
    resp.asset_name = updated_request.asset.name if updated_request.asset else None
    resp.field_names = [field_id_map.get(fid, "") for fid in field_ids]
    
    return resp
