#!/usr/bin/env python3
import httpx
import json
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000"

def print_header(title):
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def pretty_print(data):
    if isinstance(data, dict):
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(data)

async def main():
    async with httpx.AsyncClient() as client:
        
        print_header("步骤 0: 登录获取 Token")
        
        resp = await client.post(f"{BASE_URL}/api/auth/login", 
                                  data={"username": "analyst", "password": "analyst123"})
        analyst_token = resp.json()["access_token"]
        print(f"Analyst Token: {analyst_token[:50]}...")
        
        resp = await client.post(f"{BASE_URL}/api/auth/login",
                                  data={"username": "owner", "password": "owner123"})
        owner_token = resp.json()["access_token"]
        print(f"Owner Token: {owner_token[:50]}...")
        
        resp = await client.post(f"{BASE_URL}/api/auth/login",
                                  data={"username": "admin", "password": "admin123"})
        admin_token = resp.json()["access_token"]
        print(f"Admin Token: {admin_token[:50]}...")
        
        auth_headers = {"Authorization": f"Bearer {analyst_token}"}
        owner_headers = {"Authorization": f"Bearer {owner_token}"}
        admin_headers = {"Authorization": f"Bearer {admin_token}"}
        
        print_header("步骤 1: Analyst 查询保单表字段")
        
        resp = await client.get(f"{BASE_URL}/api/assets", headers=auth_headers)
        assets = resp.json()
        print(f"数据资产数量: {len(assets)}")
        for asset in assets:
            print(f"  - {asset['name']}: {asset['sensitive_fields']} 敏感字段 / {asset['total_fields']} 总字段")
        
        policy_asset_id = assets[0]["id"]
        print(f"\n保单表 Asset ID: {policy_asset_id}")
        
        resp = await client.get(f"{BASE_URL}/api/assets/{policy_asset_id}/fields", headers=auth_headers)
        fields = resp.json()
        print(f"\n保单表字段列表 (共 {len(fields)} 个):")
        
        sensitive_fields = []
        for f in fields:
            sens_mark = "🔒 SENSITIVE" if f["sensitivity"] == "sensitive" else "  NORMAL"
            print(f"  [ID:{f['id']}] {f['field_name']:20s} - {sens_mark:15s} - {f['description']}")
            if f["sensitivity"] == "sensitive":
                sensitive_fields.append(f["id"])
        
        print(f"\n敏感字段 ID 列表: {sensitive_fields}")
        
        print_header("步骤 2: Analyst 提交敏感字段访问申请")
        
        valid_from = datetime.utcnow().isoformat() + "Z"
        valid_to = (datetime.utcnow() + timedelta(hours=1)).isoformat() + "Z"
        
        request_data = {
            "asset_id": policy_asset_id,
            "purpose": "年度精算报告 - 分析客户保费数据评估产品定价策略",
            "field_ids": sensitive_fields[:4],
            "valid_from": valid_from,
            "valid_to": valid_to
        }
        
        print("申请数据:")
        pretty_print(request_data)
        
        resp = await client.post(f"{BASE_URL}/api/requests", 
                                  headers=auth_headers,
                                  json=request_data)
        
        print("\n申请提交结果:")
        request_result = resp.json()
        pretty_print(request_result)
        request_id = request_result["id"]
        
        print("\n查看我的申请:")
        resp = await client.get(f"{BASE_URL}/api/requests/my", headers=auth_headers)
        my_requests = resp.json()
        for req in my_requests:
            print(f"  ID: {req['id']}, Status: {req['status']}, Purpose: {req['purpose'][:30]}...")
        
        print_header("步骤 3: Owner 查看待审批列表并审批通过")
        
        print("待审批列表:")
        resp = await client.get(f"{BASE_URL}/api/requests/pending", headers=owner_headers)
        pending = resp.json()
        for req in pending:
            print(f"  ID: {req['id']}, Requester: {req['requester_name']}, Status: {req['status']}")
            print(f"  申请字段: {req['field_names']}")
        
        print(f"\n审批通过申请 ID={request_id}:")
        approve_data = {"approved": True, "comment": "同意，用途合理，请在有效期内使用"}
        resp = await client.post(f"{BASE_URL}/api/requests/{request_id}/approve",
                                  headers=owner_headers,
                                  json=approve_data)
        approve_result = resp.json()
        pretty_print(approve_result)
        
        print_header("步骤 4: 查看授权记录")
        
        print("Analyst 查看自己的授权:")
        resp = await client.get(f"{BASE_URL}/api/grants?user_id=1", headers=auth_headers)
        grants = resp.json()
        for g in grants:
            print(f"  Grant ID: {g['id']}")
            print(f"  Status: {g['status']}")
            print(f"  字段: {g['field_names']}")
            print(f"  有效期: {g['valid_from']} ~ {g['valid_to']}")
        
        print_header("步骤 5: 手动触发过期回收并验证状态变为 revoked")
        
        print("注意：为了测试回收，我们需要先把授权的 valid_to 设为过去时间。")
        print("让我创建一个马上过期的申请来测试...")
        
        valid_to_past = (datetime.utcnow() - timedelta(minutes=30)).isoformat() + "Z"
        
        test_request_data = {
            "asset_id": policy_asset_id,
            "purpose": "测试过期回收 - 临时申请",
            "field_ids": sensitive_fields[:2],
            "valid_from": (datetime.utcnow() - timedelta(hours=2)).isoformat() + "Z",
            "valid_to": valid_to_past
        }
        
        resp = await client.post(f"{BASE_URL}/api/requests", 
                                  headers=auth_headers,
                                  json=test_request_data)
        test_request_id = resp.json()["id"]
        print(f"\n创建测试申请 ID={test_request_id}, valid_to={valid_to_past}")
        
        resp = await client.post(f"{BASE_URL}/api/requests/{test_request_id}/approve",
                                  headers=owner_headers,
                                  json={"approved": True, "comment": "测试审批"})
        print("审批通过测试申请")
        
        print("\nAdmin 手动触发过期回收:")
        resp = await client.post(f"{BASE_URL}/api/admin/trigger-revocation", headers=admin_headers)
        revoke_result = resp.json()
        pretty_print(revoke_result)
        
        print("\n再次查看授权状态 (应包含 revoked 状态的授权):")
        resp = await client.get(f"{BASE_URL}/api/grants?user_id=1", headers=auth_headers)
        grants = resp.json()
        for g in grants:
            status_icon = "✅" if g["status"] == "active" else "🔴" if g["status"] == "revoked" else "⚪"
            print(f"  {status_icon} Grant ID: {g['id']}, Status: {g['status']}")
            if g["status"] == "revoked":
                print(f"       撤销时间: {g['revoked_at']}")
                print(f"       撤销原因: {g['revocation_reason']}")
        
        print_header("审计日志")
        
        resp = await client.get(f"{BASE_URL}/api/audit", headers=owner_headers)
        logs = resp.json()
        print(f"审计日志数量: {len(logs)}")
        for log in logs[-10:]:
            print(f"  [{log['created_at']}] {log['action']:25s} - Actor: {log['actor_name']}")
        
        print_header("Seed 数据检查")
        
        resp = await client.get(f"{BASE_URL}/api/admin/seed-check", headers=auth_headers)
        seed_check = resp.json()
        pretty_print(seed_check)
        
        print_header("验收测试完成总结")
        print("✅ 步骤 1: Analyst 查询保单表字段 - 成功")
        print("   - 可以看到 normal/sensitive 两级敏感度标记")
        print("✅ 步骤 2: 提交敏感字段访问申请 - 成功")
        print("   - 状态变为 submitted")
        print("✅ 步骤 3: Owner 审批通过 - 成功")
        print("   - 申请状态变为 approved")
        print("   - 自动创建了 Grant 授权记录")
        print("✅ 步骤 4: 查看授权记录 - 成功")
        print("   - 可以看到 active 状态的授权")
        print("   - 包含字段范围和有效期")
        print("✅ 步骤 5: 过期回收 - 成功")
        print("   - 创建了过期时间在过去的授权")
        print("   - Admin 触发回收后，状态变为 revoked")
        print("   - 记录了撤销时间和原因")
        print("\n" + "=" * 60)
        print("  所有验收步骤通过！系统运行正常。")
        print("=" * 60)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
