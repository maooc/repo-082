# 数据资产目录与权限申请系统 (MVP)

保险集团数据资产目录与敏感字段权限申请系统的最小可行产品版本。

## 📋 功能概览

### 核心业务闭环
```
浏览数据资产 → 提交字段权限申请 → 数据域负责人审批 → 生成授权记录 → 到期回收
```

### 数据表 (6张)
| 表名 | 说明 |
|------|------|
| `users` | 用户表，角色枚举 (analyst/owner/admin) |
| `data_assets` | 数据资产表，关联 owner |
| `asset_fields` | 字段表，敏感度枚举 (normal/sensitive) |
| `access_requests` | 权限申请表，状态枚举 (submitted/approved/rejected) |
| `grants` | 授权记录表，状态枚举 (active/revoked) |
| `audit_logs` | 审计日志表 |

### API 端点 (12个)
| 方法 | 路径 | 说明 | 权限 |
|------|------|------|------|
| POST | `/api/auth/login` | JWT 登录 | 公开 |
| GET | `/api/assets` | 资产列表 (搜索/分页/数据域筛选) | 登录 |
| GET | `/api/assets/{id}` | 资产详情 | 登录 |
| GET | `/api/assets/{id}/fields` | 字段列表 (敏感度筛选) | 登录 |
| POST | `/api/requests` | 提交权限申请 | 登录 |
| GET | `/api/requests/my` | 我的申请列表 | 登录 |
| GET | `/api/requests/pending` | 待审批列表 (仅自己负责的资产) | owner+ |
| POST | `/api/requests/{id}/approve` | 审批通过/拒绝 (仅自己负责的资产) | owner+ |
| GET | `/api/grants` | 授权列表 (用户/资产/状态筛选) | 登录 |
| POST | `/api/admin/trigger-revocation` | 手动触发过期回收 | admin |
| GET | `/api/audit` | 审计日志列表 | owner+ |
| GET | `/api/admin/seed-check` | Seed 数据检查 | 登录 |

---

## 🚀 快速启动

### Docker 启动（唯一方式）

```bash
# 1. 构建镜像
docker build -t docker-question-082 .

# 2. 运行容器
docker run -d -p 18082:8000 --name docker-question-082 docker-question-082

# 3. 查看日志
docker logs -f docker-question-082

# 4. 停止服务
docker rm -f docker-question-082
```

**访问地址:**
- API: http://127.0.0.1:18082
- 健康检查: http://127.0.0.1:18082/health
- OpenAPI 文档: http://127.0.0.1:18082/docs
- OpenAPI JSON: http://127.0.0.1:18082/openapi.json

---

## 🧪 快速测试验证

### 方式一：健康检查
```bash
curl http://127.0.0.1:18082/health
```

### 方式二：运行自动化测试

```bash
# 核心业务流程测试
docker exec docker-question-082 python test_acceptance.py

# Owner 权限控制测试
docker exec docker-question-082 python test_owner_permissions.py

# 简化版 Owner 权限测试
docker exec docker-question-082 python test_simple_owner.py
```

### 方式三：手工验收

查看 [curl_examples.md](./curl_examples.md) 获取完整的手工测试 curl 命令示例（注意将端口替换为 18082）。

---

## 🔑 测试账号

| 用户名 | 密码 | 角色 | 说明 |
|--------|------|------|------|
| `analyst` | `analyst123` | analyst | 精算部分析师 - 可以申请权限 |
| `owner` | `owner123` | owner | 数据域负责人 - 可以审批自己负责资产的申请 |
| `admin` | `admin123` | admin | 系统管理员 - 可以手动触发过期回收 |

---

## 📊 Seed 保险业务数据

系统内置 3 个保险业务数据资产，共 42 个字段：

### 1. 保单主表 (`prod.insurance.policy_master`)
- 15 个字段，**6 个敏感字段**
  - 敏感字段: `customer_id`, `customer_name`, `id_card_no`, `mobile_phone`, `premium_amount`, `sum_assured`

### 2. 理赔记录表 (`prod.insurance.claim_records`)
- 12 个字段，**6 个敏感字段**
  - 敏感字段: `customer_id`, `claim_amount`, `paid_amount`, `accident_date`, `hospital_name`, `diagnosis`

### 3. 客户信息表 (`prod.customer.customer_info`)
- 15 个字段，**9 个敏感字段**
  - 敏感字段: `customer_id`, `customer_name`, `id_card_no`, `gender`, `birth_date`, `mobile_phone`, `email`, `address`, `annual_income`

---

## ✅ 完整验收步骤

### 步骤 1: Analyst 登录并查询保单表字段

#### 1.1 Analyst 登录获取 Token
```bash
curl -X POST "http://127.0.0.1:18082/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=analyst&password=analyst123"
```

#### 1.2 查询数据资产列表
```bash
ANALYST_TOKEN="eyJhbGciOiJIUzI1NiIs..."

curl -X GET "http://127.0.0.1:18082/api/assets" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

#### 1.3 查询保单主表详情
```bash
curl -X GET "http://127.0.0.1:18082/api/assets/1" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

#### 1.4 查询保单主表字段 (查看敏感度)
```bash
curl -X GET "http://127.0.0.1:18082/api/assets/1/fields" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

### 步骤 2: Analyst 提交敏感字段访问申请

```bash
curl -X POST "http://127.0.0.1:18082/api/requests" \
  -H "Authorization: Bearer $ANALYST_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "asset_id": 1,
    "purpose": "2024年度保费统计分析，需要查看投保人保费金额进行精算建模",
    "field_ids": [5, 6, 9],
    "valid_from": "2026-05-01T00:00:00Z",
    "valid_to": "2026-05-08T00:00:00Z"
  }'
```

### 步骤 3: 数据域负责人 (Owner) 审批

#### 3.1 Owner 登录
```bash
curl -X POST "http://127.0.0.1:18082/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=owner&password=owner123"
```

#### 3.2 Owner 查看待审批列表
```bash
OWNER_TOKEN="eyJhbGciOiJIUzI1NiIs..."

curl -X GET "http://127.0.0.1:18082/api/requests/pending" \
  -H "Authorization: Bearer $OWNER_TOKEN"
```

#### 3.3 Owner 审批通过
```bash
curl -X POST "http://127.0.0.1:18082/api/requests/1/approve" \
  -H "Authorization: Bearer $OWNER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "approved": true,
    "comment": "同意，用途合规，请遵守数据安全规范"
  }'
```

### 步骤 4: 查看授权记录

```bash
curl -X GET "http://127.0.0.1:18082/api/grants?user_id=1" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

### 步骤 5: 过期回收测试

```bash
# Admin 登录
curl -X POST "http://127.0.0.1:18082/api/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin&password=admin123"

ADMIN_TOKEN="..."

# 触发回收
curl -X POST "http://127.0.0.1:18082/api/admin/trigger-revocation" \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

### 步骤 6: Seed 数据检查接口验证
```bash
curl -X GET "http://127.0.0.1:18082/api/admin/seed-check" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

---

## 🎯 验收清单

| 步骤 | 验收项 | 预期结果 | 状态 |
|------|--------|----------|------|
| 1.1 | Analyst 登录 | 返回 JWT Token | ✅ |
| 1.2 | 查询资产列表 | 3 个保险业务资产 | ✅ |
| 1.4 | 查询字段列表 | 显示 normal/sensitive 两级敏感度 | ✅ |
| 2.1 | 提交申请 | 状态: submitted | ✅ |
| 3.1 | Owner 登录 | 返回 JWT Token | ✅ |
| 3.2 | 待审批列表 | 只显示自己负责资产的申请 | ✅ |
| 3.3 | 跨 Owner 审批 | 返回 403 禁止访问 | ✅ |
| 3.4 | 正常审批 | 状态变为 approved，自动创建 Grant | ✅ |
| 4.1 | 授权列表 | 状态: active | ✅ |
| 4.2 | 审计日志 | 记录关键操作 | ✅ |
| 5.1 | 手动回收接口 | Admin 可调用 | ✅ |
| 5.3 | 回收后状态 | 变为 revoked | ✅ |
| 6 | Seed 检查 | 3 users, 3 assets, 42 fields | ✅ |

---

## 🔧 技术栈

| 技术 | 版本 | 说明 |
|------|------|------|
| Python | 3.11+ | 编程语言 |
| FastAPI | 0.115.0 | Web 框架 (异步) |
| SQLAlchemy | 2.0.35 | ORM (DeclarativeBase + Mapped) |
| Alembic | 1.13.3 | 数据库迁移 |
| PostgreSQL | 15 | 数据库 |
| asyncpg | 0.30.0 | 异步 PostgreSQL 驱动 |
| psycopg | 3.2.3 | 同步 PostgreSQL 驱动 (用于 Alembic) |
| python-jose | 3.3.0 | JWT 编码/解码 |
| bcrypt | 4.0.1 | 密码哈希 |
| APScheduler | 3.10.4 | 定时任务 (过期回收) |
| Pydantic | 2.x | 数据验证 |
| httpx | 0.27.0 | 异步 HTTP 客户端 (测试用) |
| Docker | - | 容器化 |

---

## 📁 项目结构

```
082_request-system/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 主入口，路由注册，CORS，APScheduler 生命周期
│   ├── config.py            # Pydantic Settings 配置管理
│   ├── database.py          # SQLAlchemy 2.x 异步连接，Base 类，get_db 依赖
│   ├── models.py            # 6 张数据模型定义
│   ├── schemas.py           # Pydantic 请求/响应模型
│   ├── auth.py              # JWT 认证，密码哈希，角色检查依赖
│   ├── services.py          # 业务逻辑：审批、回收、审计日志
│   ├── scheduler.py         # APScheduler 定时任务配置
│   └── routers/
│       ├── __init__.py
│       ├── auth.py          # 登录接口
│       ├── assets.py        # 资产列表/详情/字段
│       ├── requests.py      # 申请/我的申请/待审批/审批 (Owner 权限收紧)
│       ├── grants.py        # 授权列表
│       ├── audit.py         # 审计日志
│       └── admin.py         # seed检查/手动回收
├── migrations/
│   ├── env.py               # Alembic 环境配置
│   └── versions/
│       └── 001_initial_schema.py  # 初始迁移脚本
├── Dockerfile               # 单文件 Docker 部署（含 PostgreSQL）
├── entrypoint.sh            # 容器启动脚本
├── .dockerignore            # Docker 构建排除文件
├── requirements.txt         # 依赖包
├── alembic.ini              # Alembic 配置
├── seed_data.py             # Seed 数据脚本 (测试账号 + 保险业务资产)
├── test_acceptance.py       # 验收测试脚本
├── test_owner_permissions.py # Owner 权限收紧测试
├── test_simple_owner.py     # 简化版 Owner 权限测试
├── curl_examples.md         # 完整的 curl 示例
└── README.md                # 本文档
```

---

## 📚 API 文档

启动服务后访问:
- **Swagger UI**: http://127.0.0.1:18082/docs
- **ReDoc**: http://127.0.0.1:18082/redoc
- **OpenAPI JSON**: http://127.0.0.1:18082/openapi.json

---

## ⚠️ 注意事项

### MVP 限制 (非企业级特性)
- 不做复杂元数据同步
- 不做血缘图谱
- 不做双人审批
- 不做访问凭证下发
- 不做完整合规矩阵
- 不接真实数据仓库、LDAP、工单系统或权限网关 (全部 Mock)

### 生产环境建议
1. **修改 Secret Key**: `SECRET_KEY` 应使用强随机字符串
2. **HTTPS**: 生产环境使用 HTTPS
3. **数据库连接池**: 根据并发调整连接池大小
4. **日志级别**: 生产环境降低日志级别
5. **健康检查**: 添加 `/health` 端点用于监控

---

## 📞 问题排查

### 常见问题

**Q: 端口被占用?**
```bash
# 查看端口占用
lsof -i :18082

# 清理旧容器
docker rm -f docker-question-082
```

**Q: 数据库连接失败?**
```bash
# 查看容器日志
docker logs docker-question-082
```

**Q: 测试数据未初始化?**
```bash
# 查看容器启动日志，确认 seed 数据加载
docker logs docker-question-082 | grep "Seed data"

# 调用 seed-check 接口验证
curl -X GET "http://127.0.0.1:18082/api/admin/seed-check" \
  -H "Authorization: Bearer $ANALYST_TOKEN"
```

---

## 📄 License

MVP 版本，仅供演示和验收测试使用。
