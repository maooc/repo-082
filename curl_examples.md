# 数据资产目录与权限申请系统 - curl 示例

基础 URL: `http://127.0.0.1:18082`

---

## 1. 登录获取 Token

### Analyst 登录
```bash
curl -X POST "http://127.0.0.1:18082/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=analyst&password=analyst123"
```

### Owner 登录
```bash
curl -X POST "http://127.0.0.1:18082/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=owner&password=owner123"
```

### Admin 登录
```bash
curl -X POST "http://127.0.0.1:18082/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"
```

**保存 Token 示例（bash）：**
```bash
ANALYST_TOKEN=$(curl -s -X POST "http://127.0.0.1:18082/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=analyst&password=analyst123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

OWNER_TOKEN=$(curl -s -X POST "http://127.0.0.1:18082/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=owner&password=owner123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

ADMIN_TOKEN=$(curl -s -X POST "http://127.0.0.1:18082/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

echo "Analyst Token: $ANALYST_TOKEN"
echo "Owner Token: $OWNER_TOKEN"
echo "Admin Token: $ADMIN_TOKEN"
```

---

## 2. 浏览数据资产与字段 (Analyst)

### 查询数据资产列表
```bash
curl -X GET "http://127.0.0.1:18082/api/assets" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

### 查询保单表详情
```bash
curl -X GET "http://127.0.0.1:18082/api/assets/1" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

### 查询保单表字段列表（含敏感度标记）
```bash
curl -X GET "http://127.0.0.1:18082/api/assets/1/fields" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

### 只查看敏感字段
```bash
curl -X GET "http://127.0.0.1:18082/api/assets/1/fields?sensitivity=sensitive" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

---

## 3. 提交敏感字段访问申请 (Analyst)

假设要申请的字段 ID：
- customer_id (通常 id=5)
- customer_name (通常 id=6)
- id_card_no (通常 id=7)
- premium_amount (通常 id=9)

### 提交申请
```bash
curl -X POST "http://127.0.0.1:18082/api/requests" \
  -H "Authorization: Bearer $ANALYST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "asset_id": 1,
    "purpose": "年度精算报告 - 需要分析客户保费数据以评估产品定价策略",
    "field_ids": [5, 6, 7, 9],
    "valid_from": "2026-05-01T00:00:00Z",
    "valid_to": "2026-05-15T23:59:59Z"
  }'
```

### 查看我的申请
```bash
curl -X GET "http://127.0.0.1:18082/api/requests/my" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

### 按状态筛选我的申请
```bash
curl -X GET "http://127.0.0.1:18082/api/requests/my?status=submitted" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

---

## 4. 数据域负责人审批 (Owner)

### 查看待审批列表
```bash
curl -X GET "http://127.0.0.1:18082/api/requests/pending" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

### 审批通过 (假设申请 ID=1)
```bash
curl -X POST "http://127.0.0.1:18082/api/requests/1/approve" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "approved": true,
    "comment": "同意，用途合理，请在有效期内使用"
  }'
```

### 审批拒绝
```bash
curl -X POST "http://127.0.0.1:18082/api/requests/1/approve" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "approved": false,
    "comment": "用途描述不够详细，请补充说明具体分析场景"
  }'
```

---

## 5. 查看授权记录

### Analyst 查看自己的授权
```bash
curl -X GET "http://127.0.0.1:18082/api/grants?user_id=1" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

### 查看所有授权 (Owner 或 Analyst)
```bash
curl -X GET "http://127.0.0.1:18082/api/grants" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

### 按状态筛选授权
```bash
curl -X GET "http://127.0.0.1:18082/api/grants?status=active" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

---

## 6. 模拟过期并触发回收 (Admin)

### 手动触发回收检查（会回收所有已过期的授权）
```bash
curl -X POST "http://127.0.0.1:18082/api/admin/trigger-revocation" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

### 验证回收结果
```bash
curl -X GET "http://127.0.0.1:18082/api/grants?status=revoked" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

---

## 7. 审计日志

### 查看所有审计日志
```bash
curl -X GET "http://127.0.0.1:18082/api/audit" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

### 按操作类型筛选
```bash
# 审批通过记录
curl -X GET "http://127.0.0.1:18082/api/audit?action=request_approved" \
  -H "Authorization: Bearer $OWNER_TOKEN"

# 回收记录
curl -X GET "http://127.0.0.1:18082/api/audit?action=grant_expired_revoked" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

---

## 8. Seed 数据检查

```bash
curl -X GET "http://127.0.0.1:18082/api/admin/seed-check" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

---

## 9. 健康检查与 OpenAPI

### 健康检查
```bash
curl -X GET "http://127.0.0.1:18082/health"
```

### 根路径
```bash
curl -X GET "http://127.0.0.1:18082/"
```

### OpenAPI 文档
浏览器访问: `http://127.0.0.1:18082/docs`

### OpenAPI JSON
```bash
curl -X GET "http://127.0.0.1:18082/openapi.json"
```
