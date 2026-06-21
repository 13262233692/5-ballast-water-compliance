import os
from fastapi import APIRouter, Depends, HTTPException, Query, Body
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime
from app.core.database import get_db
from app import schemas
from app.models import AuditExportStatus
from app.services.audit_export_service import AuditExportService
from app.tasks.task_queue import task_queue
from app.core.config import settings

router = APIRouter()


@router.post("/export", response_model=schemas.AuditExportTask)
async def create_audit_export(
    payload: schemas.AuditExportCreate,
    db: Session = Depends(get_db)
):
    try:
        task = AuditExportService.create_task(db, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if task.status == AuditExportStatus.PENDING:
        await task_queue.submit(
            "audit_export",
            {
                "task_id": task.export_code,
                "export_code": task.export_code,
                "task_db_id": task.id,
            },
            task_id=f"audit_export:{task.export_code}",
        )

    return task


@router.get("/export", response_model=List[schemas.AuditExportTask])
def list_audit_exports(
    skip: int = 0,
    limit: int = 100,
    voyage_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return AuditExportService.list_tasks(
        db, skip=skip, limit=limit, voyage_id=voyage_id, status=status
    )


@router.get("/export/{task_id}", response_model=schemas.AuditExportTask)
def get_audit_export(task_id: int, db: Session = Depends(get_db)):
    task = AuditExportService.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Export task not found")
    return task


@router.get("/export/code/{export_code}", response_model=schemas.AuditExportTask)
def get_audit_export_by_code(export_code: str, db: Session = Depends(get_db)):
    task = AuditExportService.get_task_by_code(db, export_code)
    if not task:
        raise HTTPException(status_code=404, detail="Export task not found")
    return task


@router.post("/export/{task_id}/retry", response_model=schemas.AuditExportTask)
async def retry_audit_export(
    task_id: int,
    payload: Optional[schemas.AuditExportRetry] = Body(None),
    db: Session = Depends(get_db)
):
    try:
        request_by = None
        if payload and payload.request_by:
            request_by = payload.request_by
        task = AuditExportService.retry_task(db, task_id, request_by=request_by)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if task.status == AuditExportStatus.PENDING:
        await task_queue.submit(
            "audit_export",
            {
                "task_id": task.export_code,
                "export_code": task.export_code,
                "task_db_id": task.id,
            },
            task_id=f"audit_export:{task.export_code}",
        )

    return task


@router.get("/export/{task_id}/download")
async def download_audit_export(task_id: int, db: Session = Depends(get_db)):
    task = AuditExportService.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Export task not found")
    if task.status != AuditExportStatus.COMPLETED:
        raise HTTPException(
            status_code=409,
            detail=f"Export task not completed yet (status: {task.status})"
        )
    file_path = AuditExportService.get_output_file_path(task)
    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Output file missing or deleted")

    filename = f"{task.export_code}.zip"
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/zip",
        headers={
            "X-File-Sha256": task.output_file_hash_sha256 or "",
            "X-File-Size": str(task.output_file_size_bytes or 0),
        },
    )
