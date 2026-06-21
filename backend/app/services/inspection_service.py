from typing import List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models import InspectionImage, InspectionTask, Sample
from app import schemas
from app.services.object_storage import object_storage
from app.tasks.task_queue import task_queue
import uuid


class InspectionService:
    @staticmethod
    async def upload_image(
        db: Session,
        sample_id: int,
        file_content: bytes,
        file_name: str,
        content_type: str,
        uploaded_by: Optional[str] = None,
        magnification: Optional[str] = None,
        capture_device: Optional[str] = None
    ) -> Tuple[InspectionImage, bool]:
        sample = db.query(Sample).filter(Sample.id == sample_id).first()
        if not sample:
            raise ValueError("Sample not found")

        file_hash = await object_storage.compute_sha256(file_content)

        existing_image = db.query(InspectionImage).filter(
            InspectionImage.file_hash_sha256 == file_hash,
            InspectionImage.sample_id == sample_id
        ).first()

        if existing_image:
            return existing_image, False

        file_ext = file_name.split(".")[-1].lower() if "." in file_name else ""
        image_key = object_storage.generate_key(prefix=f"inspection/{sample_id}", file_ext=file_ext)

        file_hash_saved, file_size = await object_storage.upload_file(image_key, file_content)

        image_in = schemas.InspectionImageCreate(
            image_key=image_key,
            sample_id=sample_id,
            file_name=file_name,
            file_size_bytes=file_size,
            content_type=content_type,
            file_hash_sha256=file_hash_saved,
            magnification=magnification,
            capture_device=capture_device,
            uploaded_by=uploaded_by
        )

        image = InspectionImage(**image_in.model_dump())
        db.add(image)

        if sample.status == "collected":
            sample.status = "in_analysis"

        db.commit()
        db.refresh(image)

        return image, True

    @staticmethod
    def get_image(db: Session, image_id: int) -> Optional[InspectionImage]:
        return db.query(InspectionImage).filter(InspectionImage.id == image_id).first()

    @staticmethod
    def get_image_by_key(db: Session, image_key: str) -> Optional[InspectionImage]:
        return db.query(InspectionImage).filter(InspectionImage.image_key == image_key).first()

    @staticmethod
    def list_images(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        sample_id: Optional[int] = None,
        file_hash: Optional[str] = None
    ) -> List[InspectionImage]:
        query = db.query(InspectionImage)
        if sample_id:
            query = query.filter(InspectionImage.sample_id == sample_id)
        if file_hash:
            query = query.filter(InspectionImage.file_hash_sha256 == file_hash)
        return query.order_by(desc(InspectionImage.uploaded_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_images(db: Session, sample_id: Optional[int] = None, file_hash: Optional[str] = None) -> int:
        query = db.query(InspectionImage)
        if sample_id:
            query = query.filter(InspectionImage.sample_id == sample_id)
        if file_hash:
            query = query.filter(InspectionImage.file_hash_sha256 == file_hash)
        return query.count()

    @staticmethod
    async def submit_detection_task(
        db: Session,
        sample_id: int,
        image_id: Optional[int] = None,
        priority: int = 0
    ) -> InspectionTask:
        sample = db.query(Sample).filter(Sample.id == sample_id).first()
        if not sample:
            raise ValueError("Sample not found")

        if image_id:
            image = db.query(InspectionImage).filter(InspectionImage.id == image_id).first()
            if not image:
                raise ValueError("Image not found")

        task_code = f"DET-{uuid.uuid4().hex[:12].upper()}"

        task_in = schemas.InspectionTaskCreate(
            task_code=task_code,
            sample_id=sample_id,
            image_id=image_id,
            status="pending",
            priority=priority
        )

        task = InspectionTask(**task_in.model_dump())
        db.add(task)
        db.commit()
        db.refresh(task)

        await task_queue.submit("microbe_detection", {
            "task_id": task_code,
            "image_id": image_id,
            "sample_id": sample_id,
            "task_db_id": task.id
        }, task_id=task_code)

        return task

    @staticmethod
    def get_task(db: Session, task_id: int) -> Optional[InspectionTask]:
        return db.query(InspectionTask).filter(InspectionTask.id == task_id).first()

    @staticmethod
    def get_task_by_code(db: Session, task_code: str) -> Optional[InspectionTask]:
        return db.query(InspectionTask).filter(InspectionTask.task_code == task_code).first()

    @staticmethod
    def list_tasks(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        sample_id: Optional[int] = None,
        status: Optional[str] = None,
        review_status: Optional[str] = None
    ) -> List[InspectionTask]:
        query = db.query(InspectionTask)
        if sample_id:
            query = query.filter(InspectionTask.sample_id == sample_id)
        if status:
            query = query.filter(InspectionTask.status == status)
        if review_status:
            query = query.filter(InspectionTask.review_status == review_status)
        return query.order_by(desc(InspectionTask.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_tasks(
        db: Session,
        sample_id: Optional[int] = None,
        status: Optional[str] = None,
        review_status: Optional[str] = None
    ) -> int:
        query = db.query(InspectionTask)
        if sample_id:
            query = query.filter(InspectionTask.sample_id == sample_id)
        if status:
            query = query.filter(InspectionTask.status == status)
        if review_status:
            query = query.filter(InspectionTask.review_status == review_status)
        return query.count()

    @staticmethod
    def update_review_status(
        db: Session,
        task_id: int,
        review_status: str,
        reviewed_by: str,
        review_comment: Optional[str] = None
    ) -> Optional[InspectionTask]:
        task = InspectionService.get_task(db, task_id)
        if not task:
            return None

        task.review_status = review_status
        task.reviewed_by = reviewed_by
        task.reviewed_at = datetime.utcnow()
        task.review_comment = review_comment

        if review_status == "approved":
            sample = db.query(Sample).filter(Sample.id == task.sample_id).first()
            if sample and sample.status == "analyzed":
                sample.status = "reviewed"

        db.commit()
        db.refresh(task)
        return task

    @staticmethod
    async def delete_image(db: Session, image_id: int) -> bool:
        image = InspectionService.get_image(db, image_id)
        if not image:
            return False

        await object_storage.delete_file(image.image_key)
        db.delete(image)
        db.commit()
        return True
