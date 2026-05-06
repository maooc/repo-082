#!/usr/bin/env python3
"""
简单测试资产 owner 权限收紧功能
"""
import httpx
import asyncio
from datetime import datetime, timedelta, timezone
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select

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
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async with async_session() as session:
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

async def main():
    print_header("准备测试环境")
    await create_test_data()

    async with httpx.AsyncClient() as client:

        print_header("登录获取 Token")

        resp = await client.post(f"{BASE_URL}/api/auth/login",
                                  data={"username": "analyst", "password": "analyst123"})
        analyst_token = resp.json()["access_token"]

        resp = await client.post(f"{BASE_URL}/api/auth/login",
                                  data={"username": "owner", "password": "owner123"})
        owner_token = resp.json()["access_token"]

        resp = await client.post(f"{BASE_URL}/api/auth/login",
                                  data={"username": "owner2", "password": "owner123"})
        owner2_token = resp.json()["access_token"]

        print(f"Analyst: {analyst_token[:30]}...")
        print(f"Owner: {owner_token[:30]}...")
        print(f"Owner2: {owner2_token[:30]}...")

        analyst_headers = {"Authorization": f"Bearer {analyst_token}"}
        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        owner2_headers = {"Authorization": f"Bearer {owner2_token}"}

        print_header("查看资产的 owner 分配")
        resp = await client.get(f"{BASE_URL}/api/assets", headers=analyst_headers)
        assets = resp.json()
        for asset in assets:
            print(f"  - {asset['name']}: owner_id={asset['owner_id']}")

        owner_assets = [a for a in assets if a['owner_id'] == 2]
        owner2_assets = [a for a in assets if a['owner_id'] != 2]

        print(f"\nOwner (id=2) 负责的资产: {[a['name'] for a in owner_assets]}")
        print(f"Owner2 负责的资产: {[a['name'] for a in owner2_assets]}")

        print_header("Analyst 提交两个新申请")

        now = datetime.now(timezone.utc)
        valid_from = now.isoformat().replace("+00:00", "Z")
        valid_to = (now + timedelta(hours=1)).isoformat().replace("+00:00", "Z")

        if owner_assets:
            asset = owner_assets[0]
            request_data = {
                "asset_id": asset["id"],
                "purpose": f"Owner权限测试 - 申请 {asset['name']}",
                "field_ids": [1, 2],
                "valid_from": valid_from,
                "valid_to": valid_to
            }
            resp = await client.post(f"{BASE_URL}/api/requests",
                                      headers=analyst_headers,
                                      json=request_data)
            print(f"提交申请到 {asset['name']} (owner_id={asset['owner_id']}): status={resp.status_code}")
            if resp.status_code == 201:
                print(f"  申请 ID: {resp.json()['id']}")

        if owner2_assets:
            asset = owner2_assets[0]
            request_data2 = {
                "asset_id": asset["id"],
                "purpose": f"Owner2权限测试 - 申请 {asset['name']}",
                "field_ids": [31, 32],
                "valid_from": valid_from,
                "valid_to": valid_to
            }
            resp = await client.post(f"{BASE_URL}/api/requests",
                                      headers=analyst_headers,
                                      json=request_data2)
            print(f"提交申请到 {asset['name']} (owner_id={asset['owner_id']}): status={resp.status_code}")
            if resp.status_code == 201:
                print(f"  申请 ID: {resp.json()['id']}")

        print_header("检查待审批列表过滤")

        print("\n=== Owner (id=2) 查看待审批列表 ===")
        resp = await client.get(f"{BASE_URL}/api/requests/pending", headers=owner_headers)
        owner_pending = resp.json()
        print(f"Owner 看到的待审批数量: {len(owner_pending)}")
        for req in owner_pending:
            print(f"  - 申请 ID: {req['id']}, 资产: {req['asset_name']}")

        print("\n=== Owner2 查看待审批列表 ===")
        resp = await client.get(f"{BASE_URL}/api/requests/pending", headers=owner2_headers)
        owner2_pending = resp.json()
        print(f"Owner2 看到的待审批数量: {len(owner2_pending)}")
        for req in owner2_pending:
            print(f"  - 申请 ID: {req['id']}, 资产: {req['asset_name']}")

        print_header("验证过滤结果")

        owner_ok = True
        for req in owner_pending:
            asset = next((a for a in assets if a['name'] == req['asset_name']), None)
            if asset and asset['owner_id'] != 2:
                print(f"❌ Owner 看到了不属于自己的申请: {req['asset_name']} (owner_id={asset['owner_id']})")
                owner_ok = False

        owner2_ok = True
        for req in owner2_pending:
            asset = next((a for a in assets if a['name'] == req['asset_name']), None)
            if asset and asset['owner_id'] == 2:
                print(f"❌ Owner2 看到了不属于自己的申请: {req['asset_name']} (owner_id={asset['owner_id']})")
                owner2_ok = False

        if owner_ok and owner2_ok and owner2_pending:
            print("✅ 待审批列表过滤正确！")

        print_header("测试跨 Owner 审批")

        owner_pending_req = None
        for req in owner_pending:
            asset = next((a for a in assets if a['name'] == req['asset_name']), None)
            if asset and asset['owner_id'] == 2:
                owner_pending_req = req
                break

        if owner_pending_req:
            req_id = owner_pending_req['id']
            print(f"\n测试: Owner2 尝试审批 Owner (id=2) 的申请 (ID={req_id})")

            approve_data = {"approved": True, "comment": "跨Owner审批测试"}
            resp = await client.post(f"{BASE_URL}/api/requests/{req_id}/approve",
                                      headers=owner2_headers,
                                      json=approve_data)

            print(f"  响应状态码: {resp.status_code}")
            if resp.status_code == 403:
                print(f"  ✅ 预期结果: 403 禁止访问 - 权限控制生效！")
                print(f"  错误信息: {resp.json().get('detail', '')}")
            elif resp.status_code == 200:
                print(f"  ❌ 错误: 跨Owner审批成功了，这是BUG！")
            else:
                print(f"  响应: {resp.json()}")

        print_header("测试正常审批（Owner 审批自己的申请）")

        if owner_pending_req:
            req_id = owner_pending_req['id']
            print(f"\nOwner (id=2) 审批自己的申请 (ID={req_id})")

            approve_data = {"approved": True, "comment": "同意"}
            resp = await client.post(f"{BASE_URL}/api/requests/{req_id}/approve",
                                      headers=owner_headers,
                                      json=approve_data)

            print(f"  响应状态码: {resp.status_code}")
            if resp.status_code == 200:
                print(f"  ✅ 审批成功！")
                result = resp.json()
                print(f"  申请状态: {result['status']}")

        print_header("测试总结")
        print("""
权限控制测试:
1. 待审批列表过滤: 每个 Owner 只能看到自己负责资产的申请
2. 审批权限控制: 只有资产的 Owner 才能审批对应申请
""")

if __name__ == "__main__":
    asyncio.run(main())
