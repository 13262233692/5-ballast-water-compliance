from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.database import Base, engine
from app.api.v1 import base, inspection, discharge, ports_rules, sample_parser, audit_export
from app.tasks.task_queue import task_queue


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    await task_queue.start()
    yield
    await task_queue.stop()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="远洋船舶环保合规部门压载水微生物检测与排放申报系统",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


app.include_router(base.router, prefix="/api/v1", tags=["基础数据"])
app.include_router(inspection.router, prefix="/api/v1/inspection", tags=["检测管理"])
app.include_router(discharge.router, prefix="/api/v1/discharge", tags=["排放申报"])
app.include_router(ports_rules.router, prefix="/api/v1/config", tags=["配置管理"])
app.include_router(sample_parser.router, prefix="/api/v1/sample-message", tags=["采样报文"])
app.include_router(audit_export.router, prefix="/api/v1/audit", tags=["港口国检查导出"])
