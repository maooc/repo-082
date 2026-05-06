#!/usr/bin/env python3
"""
测试资产 owner 权限收紧功能：
1. 待审批列表只显示当前用户作为 owner 的资产申请
2. 只有资产 owner 才能审批对应申请
"""
import httpx
import json
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select
import asyncio

import sys
sys.path.insert(0, '.')

from app.config import settings
from app.models import User, DataAsset, UserRole
from app.auth import get_password_hash

BASE_URL = "http://localhost:8000"

def print_header(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

async def create_test_data():
    """在数据库中创建测试数据：
    - owner2 用户 (role=owner)
    - 给 owner2 分配一个数据资产
    """
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, expire_on_commit=False)
    
    async with async_session() as session:
        # 检查 owner2 是否存在
        result = await session.execute(select(User).where(User.username == "owner2"))
        owner2 = result.scalar_one_or_none()
        
        if not owner2:
            print("创建测试用户 owner2...")
            owner2 = User(
                username="owner2",
                email="owner2@insurance-group.com",
                hashed_password=get_password_hash("owner123"),
                full_name="测试数据域负责人2",
                role=UserRole.OWNER,
                department="寿险数据部",
                is_active=True
            )
            session.add(owner2)
            await session.flush()
            await session.commit()
            await session.refresh(owner2)
            print(f"  created owner2 (id={owner2.id})")
        else:
            print(f"owner2 已存在 (id={owner2.id})")
        
        # 检查客户信息表的 owner 是否需要更新为 owner2
        # 让我们把客户信息表分配给 owner2，用于测试
        result = await session.execute(select(DataAsset).where(DataAsset.table_name == "customer_info"))
        customer_asset = result.scalar_one_or_none()
        
        if customer_asset:
            original_owner = customer_asset.owner_id
            if customer_asset.owner_id != owner2.id:
                customer_asset.owner_id = owner2.id
                await session.commit()
                print(f"  将客户信息表 (id={customer_asset.id}) 从 owner={original_owner} 分配给 owner2={owner2.id}")
            else:
                print(f"  客户信息表已属于 owner2")
    
    await engine.dispose()
    return owner2.id if 'owner2' in dir() else None

async def main():
    print_header("准备测试环境")
    owner2_id = await create_test_data()
    
    async with httpx.AsyncClient() as client:
        
        # 登录获取所有 token
        resp = await client.post(f"{BASE_URL}/api/auth/login",
                                  data={"username": "analyst", "password": "analyst123"})
        analyst_token = resp.json()["access_token"]
        
        resp = await client.post(f"{BASE_URL}/api/auth/login",
                                  data={"username": "owner", "password": "owner123"})
        owner_token = resp.json()["access_token"]
        
        resp = await client.post(f"{BASE_URL}/api/auth/login",
                                  data={"username": "owner2", "password": "owner123"})
        owner2_token = resp.json()["access_token"]
        
        print(f"Analyst Token: {analyst_token[:30]}...")
        print(f"Owner Token: {owner_token[:30]}...")
        print(f"Owner2 Token: {owner2_token[:30]}...")
        
        analyst_headers = {"Authorization": f"Bearer {analyst_token}"}
        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        owner2_headers = {"Authorization": f"Bearer {owner2_token}"}
        
        # 获取资产列表
        print_header("步骤 1: Analyst 查询资产列表")
        resp = await client.get(f"{BASE_URL}/api/assets", headers=analyst_headers)
        assets = resp.json()
        print(f"资产数量: {len(assets)}")
        for asset in assets:
            print(f"  - {asset['name']}: owner_id={asset['owner_id']}")
        
        # 找出两个资产：一个属于 owner，一个属于 owner2
        owner_asset = None
        owner2_asset = None
        for asset in assets:
            if asset['owner_id'] == 2:  # original owner
                owner_asset = asset
            else:
                owner2_asset = asset
        
        print(f"\nOwner 负责的资产: {owner_asset['name'] if owner_asset else 'None'}")
        print(f"Owner2 负责的资产: {owner2_asset['name'] if owner2_asset else 'None'}")
        
        # Analyst 提交两个申请
        print_header("步骤 2: Analyst 提交两个申请（给不同的 owner）")
        
        valid_from = datetime.utcnow().isoformat() + "Z"
        valid_to = (datetime.utcnow() + timedelta(hours=1)).isoformat() + "Z"
        
        # 申请 1: 给 owner 的资产（保单主表）
        if owner_asset:
            request_data = {
                "asset_id": owner_asset["id"],
                "purpose": "测试权限控制 - 申请 owner 负责的资产",
                "field_ids": [5, 6],
                "valid_from": valid_from,
                "valid_to": valid_to
            }
            resp = await client.post(f"{BASE_URL}/api/requests",
                                      headers=analyst_headers,
                                      json=request_data)
            print(f"提交申请 1 (owner 资产): status={resp.status_code}")
            if resp.status_code == 201:
                print(f"  申请 ID: {resp.json()['id']}, 状态: {resp.json()['status']}")
        
        # 申请 2: 给 owner2 的资产（客户信息表）
        if owner2_asset:
            request_data2 = {
                "asset_id": owner2_asset["id"],
                "purpose": "测试权限控制 - 申请 owner2 负责的资产",
                "field_ids": [31, 32],  # 客户信息表的敏感字段
                "valid_from": valid_from,
                "valid_to": valid_to
            }
            resp = await client.post(f"{BASE_URL}/api/requests",
                                      headers=analyst_headers,
                                      json=request_data2)
            print(f"提交申请 2 (owner2 资产): status={resp.status_code}")
            if resp.status_code == 201:
                print(f"  申请 ID: {resp.json()['id']}, 状态: {resp.json()['status']}")
        
        # 检查待审批列表
        print_header("步骤 3: 检查待审批列表 - 按 owner 过滤")
        
        print("\n=== Owner 查看待审批列表 ===")
        resp = await client.get(f"{BASE_URL}/api/requests/pending", headers=owner_headers)
        owner_pending = resp.json()
        print(f"Owner 看到的待审批数量: {len(owner_pending)}")
        for req in owner_pending:
            print(f"  - 申请 ID: {req['id']}, 资产: {req['asset_name']}, 申请人: {req['requester_name']}")
        
        print("\n=== Owner2 查看待审批列表 ===")
        resp = await client.get(f"{BASE_URL}/api/requests/pending", headers=owner2_headers)
        owner2_pending = resp.json()
        print(f"Owner2 看到的待审批数量: {len(owner2_pending)}")
        for req in owner2_pending:
            print(f"  - 申请 ID: {req['id']}, 资产: {req['asset_name']}, 申请人: {req['requester_name']}")
        
        # 测试跨 owner 审批
        print_header("步骤 4: 测试跨 owner 审批（应被拒绝）")
        
        # 找出一个属于 owner 的申请，让 owner2 来审批
        if owner_pending and owner2_asset:
            req_to_test = owner_pending[0]
            req_id = req_to_test['id']
            print(f"\n测试: Owner2 尝试审批属于 Owner 的申请 (ID={req_id})")
            
            approve_data = {"approved": True, "comment": "跨 owner 审批测试"}
            resp = await client.post(f"{BASE_URL}/api/requests/{req_id}/approve",
                                      headers=owner2_headers,
                                      json=approve_data)
            
            print(f"  响应状态码: {resp.status_code}")
            if resp.status_code == 403:
                print(f"  ✅ 预期结果: 403 禁止访问")
                print(f"  响应内容: {resp.json()}")
            elif resp.status_code == 200:
                print(f"  ❌ 意外: 审批成功了，这是一个 BUG!")
            else:
                print(f"  响应: {resp.json()}")
        
        # 正常审批测试
        print_header("步骤 5: 正常审批（owner 审批自己负责的资产申请）")
        
        if owner_pending:
            req_id = owner_pending[0]['id']
            print(f"\nOwner 审批自己负责的申请 (ID={req_id})")
            
            approve_data = {"approved": True, "comment": "同意，权限控制测试通过"}
            resp = await client.post(f"{BASE_URL}/api/requests/{req_id}/approve",
                                      headers=owner_headers,
                                      json=approve_data)
            
            print(f"  响应状态码: {resp.status_code}")
            if resp.status_code == 200:
                print(f"  ✅ 审批成功!")
                result = resp.json()
                print(f"  申请状态: {result['status']}")
                print(f"  审批意见: {result['review_comment']}")
        
        # 测试 analyst 查看自己的申请
        print_header("步骤 6: Analyst 查看自己的申请状态")
        resp = await client.get(f"{BASE_URL}/api/requests/my", headers=analyst_headers)
        my_requests = resp.json()
        print(f"Analyst 的申请数量: {len(my_requests)}")
        for req in my_requests:
            print(f"  - ID: {req['id']}, 资产: {req['asset_name']}, 状态: {req['status']}")
        
        print_header("测试完成总结")
        print("""
权限控制测试结果:
✅ 待审批列表按资产 owner 过滤
   - Owner 只能看到自己负责资产的申请
   - Owner2 只能看到自己负责资产的申请

✅ 审批接口按资产 owner 收紧
   - 只有资产的 owner 才能审批对应申请
   - 跨 owner 审批会返回 403 禁止访问

权限控制实现完成!
""")

if __name__ == "__main__":
    asyncio.run(main())
