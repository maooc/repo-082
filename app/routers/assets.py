from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import User, DataAsset, AssetField, FieldSensitivity
from app.schemas import DataAssetResponse, AssetFieldResponse

router = APIRouter(prefix="/api/assets", tags=["Data Assets"])

@router.get("", response_model=List[DataAssetResponse])
async def list_assets(
    search: Optional[str] = Query(None, description="Search by name or qualified_name"),
    data_domain: Optional[str] = Query(None, description="Filter by data domain"),
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[DataAssetResponse]:
    query = select(DataAsset).options(selectinload(DataAsset.owner), selectinload(DataAsset.fields))
    
    if search:
        search_pattern = f"%{search}%"
        query = query.where((DataAsset.name.ilike(search_pattern)) | (DataAsset.qualified_name.ilike(search_pattern)))
    
    if data_domain:
        query = query.where(DataAsset.data_domain == data_domain)
    
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    assets = list(result.scalars().unique().all())
    
    response_list = []
    for asset in assets:
        total_fields = len(asset.fields)
        sensitive_fields = sum(1 for f in asset.fields if f.sensitivity == FieldSensitivity.SENSITIVE)
        
        response = DataAssetResponse(
            id=asset.id,
            name=asset.name,
            qualified_name=asset.qualified_name,
            asset_type=asset.asset_type,
            description=asset.description,
            database_name=asset.database_name,
            schema_name=asset.schema_name,
            table_name=asset.table_name,
            data_domain=asset.data_domain,
            owner_id=asset.owner_id,
            owner_name=asset.owner.username if asset.owner else None,
            total_fields=total_fields,
            sensitive_fields=sensitive_fields,
            created_at=asset.created_at,
            updated_at=asset.updated_at
        )
        response_list.append(response)
    
    return response_list

@router.get("/{asset_id}", response_model=DataAssetResponse)
async def get_asset_detail(
    asset_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> DataAssetResponse:
    query = select(DataAsset).options(selectinload(DataAsset.owner), selectinload(DataAsset.fields)).where(DataAsset.id == asset_id)
    result = await db.execute(query)
    asset = result.scalar_one_or_none()
    
    if not asset:
        raise HTTPException(status_code=404, detail="Data asset not found")
    
    total_fields = len(asset.fields)
    sensitive_fields = sum(1 for f in asset.fields if f.sensitivity == FieldSensitivity.SENSITIVE)
    
    return DataAssetResponse(
        id=asset.id,
        name=asset.name,
        qualified_name=asset.qualified_name,
        asset_type=asset.asset_type,
        description=asset.description,
        database_name=asset.database_name,
        schema_name=asset.schema_name,
        table_name=asset.table_name,
        data_domain=asset.data_domain,
        owner_id=asset.owner_id,
        owner_name=asset.owner.username if asset.owner else None,
        total_fields=total_fields,
        sensitive_fields=sensitive_fields,
        created_at=asset.created_at,
        updated_at=asset.updated_at
    )

@router.get("/{asset_id}/fields", response_model=List[AssetFieldResponse])
async def list_asset_fields(
    asset_id: int,
    sensitivity: Optional[str] = Query(None, description="Filter by sensitivity: normal or sensitive"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> List[AssetFieldResponse]:
    query = select(DataAsset).where(DataAsset.id == asset_id)
    result = await db.execute(query)
    asset = result.scalar_one_or_none()
    
    if not asset:
        raise HTTPException(status_code=404, detail="Data asset not found")
    
    field_query = select(AssetField).where(AssetField.asset_id == asset_id)
    
    if sensitivity:
        try:
            sens_enum = FieldSensitivity(sensitivity.lower())
            field_query = field_query.where(AssetField.sensitivity == sens_enum)
        except ValueError:
            pass
    
    field_query = field_query.order_by(AssetField.sort_order, AssetField.id)
    field_result = await db.execute(field_query)
    fields = list(field_result.scalars().all())
    
    return [AssetFieldResponse.model_validate(f) for f in fields]
