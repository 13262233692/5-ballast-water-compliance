from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime
from app.core.database import get_db
from app import schemas
from app.services.inspection_service import InspectionService

router = APIRouter()


def _parse_capture_time(capture_time_str: Optional[str]) -> Optional[datetime]:
    if not capture_time_str:
        return None
    formats = [
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%dT%H:%M:%S.%f",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%dT%H:%M:%S.%fZ",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M:%S.%f",
    ]
    for fmt in formats:
        try:
            dt = datetime.strptime(capture_time_str, fmt)
            return dt
        except ValueError:
            continue
    return None


@router.post("/images/upload")
async def upload_inspection_image(
    sample_id: int = Form(...),
    file: UploadFile = File(...),
    magnification: Optional[str] = Form(None),
    capture_device: Optional[str] = Form(None),
    capture_time: Optional[str] = Form(None),
    uploaded_by: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="File name is required")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="File is empty")

    parsed_capture_time = _parse_capture_time(capture_time)

    try:
        image, is_new = await InspectionService.upload_image(
            db=db,
            sample_id=sample_id,
            file_content=content,
            file_name=file.filename,
            content_type=file.content_type or "application/octet-stream",
            uploaded_by=uploaded_by,
            magnification=magnification,
            capture_device=capture_device,
            capture_time=parsed_capture_time,
        )
        return {
            "image": image,
            "is_new": is_new,
            "message": "Image uploaded successfully" if is_new else "Image already exists, returned existing record"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/images", response_model=List[schemas.InspectionImage])
def list_images(
    skip: int = 0,
    limit: int = 100,
    sample_id: Optional[int] = None,
    file_hash: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return InspectionService.list_images(db, skip=skip, limit=limit, sample_id=sample_id, file_hash=file_hash)


@router.get("/images/{image_id}", response_model=schemas.InspectionImage)
def get_image(image_id: int, db: Session = Depends(get_db)):
    image = InspectionService.get_image(db, image_id)
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    return image


@router.delete("/images/{image_id}")
async def delete_image(image_id: int, db: Session = Depends(get_db)):
    success = await InspectionService.delete_image(db, image_id)
    if not success:
        raise HTTPException(status_code=404, detail="Image not found")
    return {"message": "Image deleted successfully"}


@router.post("/tasks/submit", response_model=schemas.InspectionTask)
async def submit_detection_task(
    sample_id: int,
    image_id: Optional[int] = None,
    priority: int = 0,
    db: Session = Depends(get_db)
):
    try:
        task = await InspectionService.submit_detection_task(
            db=db,
            sample_id=sample_id,
            image_id=image_id,
            priority=priority
        )
        return task
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/tasks", response_model=List[schemas.InspectionTask])
def list_tasks(
    skip: int = 0,
    limit: int = 100,
    sample_id: Optional[int] = None,
    status: Optional[str] = None,
    review_status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return InspectionService.list_tasks(
        db, skip=skip, limit=limit,
        sample_id=sample_id, status=status,
        review_status=review_status
    )


@router.get("/tasks/{task_id}", response_model=schemas.InspectionTask)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = InspectionService.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.get("/tasks/code/{task_code}", response_model=schemas.InspectionTask)
def get_task_by_code(task_code: str, db: Session = Depends(get_db)):
    task = InspectionService.get_task_by_code(db, task_code)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("/tasks/{task_id}/review", response_model=schemas.InspectionTask)
def update_review_status(
    task_id: int,
    review_status: str = Form(...),
    reviewed_by: str = Form(...),
    review_comment: Optional[str] = Form(None),
    db: Session = Depends(get_db)
):
    task = InspectionService.update_review_status(
        db, task_id=task_id,
        review_status=review_status,
        reviewed_by=reviewed_by,
        review_comment=review_comment
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
