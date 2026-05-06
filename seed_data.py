#!/usr/bin/env python3
import asyncio
import json
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select

from app.config import settings
from app.models import Base, User, DataAsset, AssetField, UserRole, FieldSensitivity
from app.auth import get_password_hash

engine = create_async_engine(settings.DATABASE_URL, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)

USERS = [
    {
        "username": "analyst",
        "email": "analyst@insurance-group.com",
        "password": "analyst123",
        "full_name": "张明 - 分析师",
        "role": UserRole.ANALYST,
        "department": "精算部",
        "is_active": True
    },
    {
        "username": "owner",
        "email": "owner@insurance-group.com",
        "password": "owner123",
        "full_name": "李华 - 数据域负责人",
        "role": UserRole.OWNER,
        "department": "数据管理部",
        "is_active": True
    },
    {
        "username": "admin",
        "email": "admin@insurance-group.com",
        "password": "admin123",
        "full_name": "王强 - 系统管理员",
        "role": UserRole.ADMIN,
        "department": "IT部",
        "is_active": True
    }
]

INSURANCE_ASSETS = [
    {
        "name": "保单主表",
        "qualified_name": "prod.insurance.policy_master",
        "asset_type": "table",
        "description": "保险保单核心信息表，包含所有有效和历史保单的基本信息",
        "database_name": "insurance_prod",
        "schema_name": "insurance",
        "table_name": "policy_master",
        "data_domain": "insurance",
        "fields": [
            {"field_name": "policy_id", "field_type": "BIGINT", "description": "保单唯一标识", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": True, "sort_order": 1},
            {"field_name": "policy_no", "field_type": "VARCHAR(50)", "description": "保单号", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 2},
            {"field_name": "product_code", "field_type": "VARCHAR(20)", "description": "产品代码", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 3},
            {"field_name": "product_name", "field_type": "VARCHAR(200)", "description": "产品名称", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 4},
            {"field_name": "customer_id", "field_type": "BIGINT", "description": "客户ID", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 5},
            {"field_name": "customer_name", "field_type": "VARCHAR(100)", "description": "投保人姓名", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 6},
            {"field_name": "id_card_no", "field_type": "VARCHAR(30)", "description": "身份证号", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 7},
            {"field_name": "mobile_phone", "field_type": "VARCHAR(20)", "description": "手机号码", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 8},
            {"field_name": "premium_amount", "field_type": "DECIMAL(18,2)", "description": "保费金额", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 9},
            {"field_name": "sum_assured", "field_type": "DECIMAL(18,2)", "description": "保额", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 10},
            {"field_name": "policy_start_date", "field_type": "DATE", "description": "保单生效日期", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 11},
            {"field_name": "policy_end_date", "field_type": "DATE", "description": "保单终止日期", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 12},
            {"field_name": "status", "field_type": "VARCHAR(20)", "description": "保单状态", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 13},
            {"field_name": "created_at", "field_type": "TIMESTAMP", "description": "创建时间", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 14},
            {"field_name": "updated_at", "field_type": "TIMESTAMP", "description": "更新时间", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 15},
        ]
    },
    {
        "name": "理赔记录表",
        "qualified_name": "prod.insurance.claim_records",
        "asset_type": "table",
        "description": "理赔申请与赔付记录表，跟踪理赔案件全生命周期",
        "database_name": "insurance_prod",
        "schema_name": "insurance",
        "table_name": "claim_records",
        "data_domain": "insurance",
        "fields": [
            {"field_name": "claim_id", "field_type": "BIGINT", "description": "理赔ID", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": True, "sort_order": 1},
            {"field_name": "claim_no", "field_type": "VARCHAR(50)", "description": "理赔号", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 2},
            {"field_name": "policy_id", "field_type": "BIGINT", "description": "关联保单ID", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 3},
            {"field_name": "customer_id", "field_type": "BIGINT", "description": "客户ID", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 4},
            {"field_name": "claim_type", "field_type": "VARCHAR(50)", "description": "理赔类型", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 5},
            {"field_name": "claim_amount", "field_type": "DECIMAL(18,2)", "description": "申请理赔金额", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 6},
            {"field_name": "paid_amount", "field_type": "DECIMAL(18,2)", "description": "实际赔付金额", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 7},
            {"field_name": "accident_date", "field_type": "DATE", "description": "事故发生日期", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 8},
            {"field_name": "hospital_name", "field_type": "VARCHAR(200)", "description": "就诊医院名称", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 9},
            {"field_name": "diagnosis", "field_type": "TEXT", "description": "诊断内容", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 10},
            {"field_name": "status", "field_type": "VARCHAR(20)", "description": "理赔状态", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 11},
            {"field_name": "claim_date", "field_type": "DATE", "description": "理赔申请日期", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 12},
        ]
    },
    {
        "name": "客户信息表",
        "qualified_name": "prod.customer.customer_info",
        "asset_type": "table",
        "description": "客户核心信息表，包含投保人和受益人的基本信息",
        "database_name": "customer_prod",
        "schema_name": "customer",
        "table_name": "customer_info",
        "data_domain": "customer",
        "fields": [
            {"field_name": "customer_id", "field_type": "BIGINT", "description": "客户ID", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": True, "sort_order": 1},
            {"field_name": "customer_name", "field_type": "VARCHAR(100)", "description": "客户姓名", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 2},
            {"field_name": "id_card_no", "field_type": "VARCHAR(30)", "description": "身份证号码", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 3},
            {"field_name": "gender", "field_type": "VARCHAR(10)", "description": "性别", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 4},
            {"field_name": "birth_date", "field_type": "DATE", "description": "出生日期", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 5},
            {"field_name": "mobile_phone", "field_type": "VARCHAR(20)", "description": "手机号码", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 6},
            {"field_name": "email", "field_type": "VARCHAR(200)", "description": "电子邮箱", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 7},
            {"field_name": "province", "field_type": "VARCHAR(50)", "description": "省份", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 8},
            {"field_name": "city", "field_type": "VARCHAR(50)", "description": "城市", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 9},
            {"field_name": "address", "field_type": "VARCHAR(500)", "description": "详细地址", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 10},
            {"field_name": "occupation", "field_type": "VARCHAR(100)", "description": "职业", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 11},
            {"field_name": "annual_income", "field_type": "DECIMAL(18,2)", "description": "年收入", "sensitivity": FieldSensitivity.SENSITIVE, "is_primary_key": False, "sort_order": 12},
            {"field_name": "risk_level", "field_type": "VARCHAR(20)", "description": "风险等级", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 13},
            {"field_name": "is_vip", "field_type": "BOOLEAN", "description": "是否VIP客户", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 14},
            {"field_name": "created_at", "field_type": "TIMESTAMP", "description": "创建时间", "sensitivity": FieldSensitivity.NORMAL, "is_primary_key": False, "sort_order": 15},
        ]
    }
]

async def seed_database():
    async with AsyncSessionLocal() as session:
        owner_user = None
        
        for user_data in USERS:
            result = await session.execute(select(User).where(User.username == user_data["username"]))
            existing = result.scalar_one_or_none()
            
            if not existing:
                new_user = User(
                    username=user_data["username"],
                    email=user_data["email"],
                    hashed_password=get_password_hash(user_data["password"]),
                    full_name=user_data["full_name"],
                    role=user_data["role"],
                    department=user_data["department"],
                    is_active=user_data["is_active"]
                )
                session.add(new_user)
                print(f"Created user: {user_data['username']} ({user_data['role'].value})")
                if user_data["role"] == UserRole.OWNER:
                    owner_user = new_user
            else:
                print(f"User already exists: {user_data['username']}")
                if user_data["role"] == UserRole.OWNER:
                    owner_user = existing
        
        await session.commit()
        
        if not owner_user:
            owner_result = await session.execute(select(User).where(User.role == UserRole.OWNER))
            owner_user = owner_result.scalar_one_or_none()
        
        for asset_data in INSURANCE_ASSETS:
            asset_result = await session.execute(
                select(DataAsset).where(DataAsset.qualified_name == asset_data["qualified_name"])
            )
            existing_asset = asset_result.scalar_one_or_none()
            
            if not existing_asset:
                new_asset = DataAsset(
                    name=asset_data["name"],
                    qualified_name=asset_data["qualified_name"],
                    asset_type=asset_data["asset_type"],
                    description=asset_data["description"],
                    database_name=asset_data["database_name"],
                    schema_name=asset_data["schema_name"],
                    table_name=asset_data["table_name"],
                    data_domain=asset_data["data_domain"],
                    owner_id=owner_user.id if owner_user else 1
                )
                session.add(new_asset)
                await session.flush()
                
                for field_data in asset_data["fields"]:
                    new_field = AssetField(
                        asset_id=new_asset.id,
                        field_name=field_data["field_name"],
                        field_type=field_data["field_type"],
                        description=field_data["description"],
                        sensitivity=field_data["sensitivity"],
                        is_primary_key=field_data["is_primary_key"],
                        sort_order=field_data["sort_order"]
                    )
                    session.add(new_field)
                
                print(f"Created asset: {asset_data['name']} with {len(asset_data['fields'])} fields")
            else:
                print(f"Asset already exists: {asset_data['name']}")
        
        await session.commit()
        print("\nSeed data completed successfully!")
        print("\nTest Accounts:")
        print("  - analyst / analyst123 (Role: analyst)")
        print("  - owner / owner123 (Role: owner, 数据资产负责人)")
        print("  - admin / admin123 (Role: admin)")
        print("\nInsurance Assets Created:")
        for asset in INSURANCE_ASSETS:
            print(f"  - {asset['name']} ({asset['qualified_name']})")

if __name__ == "__main__":
    asyncio.run(seed_database())
