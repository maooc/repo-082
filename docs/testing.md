# 测试指南

本文档说明项目的测试方式以及如何进行稳定的回归测试。

---

## 一、测试文件概述

项目目前包含以下测试文件，均位于项目根目录：

| 文件名 | 类型 | 用途 | 依赖服务 |
|--------|------|------|----------|
| `test_acceptance.py` | 端到端验收测试 | 验证核心业务流程（申请→审批→授权→回收） | 需要 API 服务运行 |
| `test_owner_permissions.py` | 权限控制测试 | 验证 Owner 权限收紧机制（待审批列表过滤、跨 Owner 审批拒绝） | 需要 API 服务 + 数据库 |
| `test_simple_owner.py` | 权限控制简化测试 | 简化版的 Owner 权限测试，快速验证核心权限逻辑 | 需要 API 服务运行 |

### 重要说明

**当前所有测试均为"端到端集成测试"，而非单元测试。** 这意味着：

- 测试通过 HTTP 客户端（`httpx`）与实际运行的 API 服务交互
- 测试依赖真实的 PostgreSQL 数据库
- 测试会修改数据库中的数据（创建申请、审批、创建授权等）
- 测试之间可能存在数据依赖

---

## 二、自动化测试运行方式

### 前置条件

Docker 容器已启动并运行：

```bash
docker build -t docker-question-082 .
docker run -d -p 18082:8000 --name docker-question-082 docker-question-082
```

### 运行测试

```bash
# 运行核心验收测试
docker exec docker-question-082 python test_acceptance.py

# 运行 Owner 权限测试
docker exec docker-question-082 python test_owner_permissions.py

# 运行简化版 Owner 权限测试
docker exec docker-question-082 python test_simple_owner.py
```

### 完整回归测试流程

```bash
# 1. 重新构建并启动容器（干净环境）
docker rm -f docker-question-082
docker build -t docker-question-082 .
docker run -d -p 18082:8000 --name docker-question-082 docker-question-082

# 2. 等待服务启动（约 15 秒）
sleep 15

# 3. 运行测试
docker exec docker-question-082 python test_acceptance.py
docker exec docker-question-082 python test_owner_permissions.py
```

---

## 三、手工验收脚本 vs 自动化测试

| 维度 | 手工验收脚本（curl_examples.md） | 自动化测试脚本（test_*.py） |
|------|---------------------------------|------------------------------|
| **用途** | 快速验证、演示、调试 | 回归测试、自动化验证 |
| **执行方式** | 手动复制 curl 命令 | 一键执行 |
| **可重复性** | 依赖人工操作 | 每次执行完全一致 |
| **适用场景** | 开发调试、功能演示 | 回归测试、功能验证 |

---

## 四、环境变量说明

项目使用 `pydantic-settings` 管理环境变量，在 Docker 容器中已通过 Dockerfile ENV 预设。

| 变量名 | 说明 | 容器内默认值 |
|--------|------|-------------|
| `DATABASE_URL` | 异步数据库连接 URL | `postgresql+asyncpg://dc_user:dc_pass_2024@localhost:5432/data_catalog_db` |
| `SYNC_DATABASE_URL` | 同步数据库连接 URL（Alembic 迁移） | `postgresql+psycopg://dc_user:dc_pass_2024@localhost:5432/data_catalog_db` |
| `SECRET_KEY` | JWT 签名密钥 | `your-secret-key-change-in-production-mvp-only` |
| `ALGORITHM` | JWT 签名算法 | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token 有效期（分钟） | `480` |

---

## 五、常见问题排查

### Q1: 测试连接被拒绝

**解决方案**：
```bash
# 检查容器是否运行
docker ps | grep docker-question-082

# 查看容器日志
docker logs docker-question-082
```

### Q2: 数据库连接失败

**解决方案**：
```bash
# 查看容器日志确认 PostgreSQL 启动
docker logs docker-question-082 | grep "PostgreSQL is ready"
```

### Q3: 测试数据冲突

**解决方案**：
```bash
# 重新构建容器（干净环境）
docker rm -f docker-question-082
docker build -t docker-question-082 .
docker run -d -p 18082:8000 --name docker-question-082 docker-question-082
```

### Q4: Token 过期

测试脚本会在每次运行时重新登录获取新 Token。如果手动测试，需要重新登录。

---

## 六、快速参考命令

```bash
# 构建并启动
docker build -t docker-question-082 .
docker run -d -p 18082:8000 --name docker-question-082 docker-question-082

# 健康检查
curl http://127.0.0.1:18082/health

# 运行测试
docker exec docker-question-082 python test_acceptance.py
docker exec docker-question-082 python test_owner_permissions.py

# 查看日志
docker logs -f docker-question-082

# 停止并清理
docker rm -f docker-question-082
```
