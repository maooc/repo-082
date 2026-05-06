from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import auth, assets, requests, grants, audit, admin
from app.scheduler import start_scheduler, stop_scheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    start_scheduler()
    yield
    stop_scheduler()

app = FastAPI(
    title="数据资产目录与权限申请系统",
    description="保险集团数据资产目录与字段级敏感权限申请审批系统 - MVP版本",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(assets.router)
app.include_router(requests.router)
app.include_router(grants.router)
app.include_router(audit.router)
app.include_router(admin.router)

@app.get("/")
async def root():
    return {
        "message": "数据资产目录与权限申请系统 - MVP",
        "docs": "/docs",
        "openapi": "/openapi.json"
    }

@app.get("/health")
async def health_check():
    return {"status": "healthy", "version": "1.0.0"}
