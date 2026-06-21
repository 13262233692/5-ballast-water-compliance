import threading
import asyncio
from typing import List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, exc
from app.models import InspectionImage, InspectionTask, Sample
from app import schemas
from app.services.object_storage import object_storage
from app.tasks.task_queue import task_queue
import uuid


_upload_locks: dict = {}
_upload_locks_lock = threading.Lock()


def _get_upload_lock(sample_id: int, file_hash: str, capture_time_str: str) -> asyncio.Lock:
    key = f"{sample_id}:{file_hash}:{capture_time_str}"
    with _upload_locks_lock:
        if key not in _upload_locks:
            _upload_locks[key] = asyncio.Lock()
        return _upload_locks[key]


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
        capture_device: Optional[str] = None,
        capture_time: Optional[datetime] = None,
    ) -> Tuple[InspectionImage, bool]:
        sample = db.query(Sample).filter(Sample.id == sample_id).first()
        if not sample:
            raise ValueError("Sample not found")

        file_hash = await object_storage.compute_sha256(file_content)

        if capture_time is None:
            if sample and sample.sampling_time:
                capture_time = sample.sampling_time.replace(tzinfo=None) if sample.sampling_time.tzinfo else sample.sampling_time
            else:
                capture_time = datetime.utcnow()
        else:
            if capture_time.tzinfo:
                capture_time = capture_time.replace(tzinfo=None)

        capture_time_str = capture_time.strftime("%Y%m%d%H%M%S")
        lock = _get_upload_lock(sample_id, file_hash, capture_time_str)

        async with lock:
            return await InspectionService._upload_image_locked(
                db=db,
                sample=sample,
                sample_id=sample_id,
                file_content=file_content,
                file_name=file_name,
                content_type=content_type,
                file_hash=file_hash,
                uploaded_by=uploaded_by,
                magnification=magnification,
                capture_device=capture_device,
                capture_time=capture_time,
            )

    @staticmethod
    async def _upload_image_locked(
        db: Session,
        sample: Sample,
        sample_id: int,
        file_content: bytes,
        file_name: str,
        content_type: str,
        file_hash: str,
        uploaded_by: Optional[str],
        magnification: Optional[str],
        capture_device: Optional[str],
        capture_time: datetime,
    ) -> Tuple[InspectionImage, bool]:
        existing_image = (
            db.query(InspectionImage)
            .filter(
                InspectionImage.sample_id == sample_id,
                InspectionImage.file_hash_sha256 == file_hash,
                InspectionImage.capture_time == capture_time,
            )
            .first()
        )
        if existing_image:
            return existing_image, False

        file_ext = file_name.split(".")[-1].lower() if "." in file_name else ""
        image_key = object_storage.generate_key(prefix=f"inspection/{sample_id}", file_ext=file_ext)

        file_exists = await object_storage.file_exists(image_key)
        if not file_exists:
            file_hash_saved, file_size = await object_storage.upload_file(image_key, file_content)
        else:
            file_size = await object_storage.get_file_size(image_key) or len(file_content)
            file_hash_saved = file_hash

        image_in = schemas.InspectionImageCreate(
            image_key=image_key,
            sample_id=sample_id,
            file_name=file_name,
            file_size_bytes=file_size,
            content_type=content_type,
            file_hash_sha256=file_hash_saved,
            magnification=magnification,
            capture_device=capture_device,
            capture_time=capture_time,
            uploaded_by=uploaded_by,
        )

        try:
            image = InspectionImage(**image_in.model_dump())
            db.add(image)

            if sample.status == "collected":
                sample.status = "in_analysis"

            db.commit()
            db.refresh(image)
            return image, True

        except exc.IntegrityError as e:
            db.rollback()
            existing_image = (
                db.query(InspectionImage)
                .filter(
                    InspectionImage.sample_id == sample_id,
                    InspectionImage.file_hash_sha256 == file_hash,
                    InspectionImage.capture_time == capture_time,
                )
                .first()
            )
            if existing_image:
                return existing_image, False
            raise e

    @staticmethod
    def get_image(db: Session, image_id: int) -> Optional[InspectionImage]:
        return db.query(InspectionImage).filter(InspectionImage.id == image_id).first()

    @staticmethod
    def get_image_by_key(db: Session, image_key: str) -> Optional[InspectionImage]:
        return db.query(InspectionImage).filter(InspectionImage.image_key == image_key).first()

    @staticmethod
    def find_duplicate_image(
        db: Session, sample_id: int, file_hash: str, capture_time: datetime
    ) -> Optional[InspectionImage]:
        return (
            db.query(InspectionImage)
            .filter(
                InspectionImage.sample_id == sample_id,
                InspectionImage.file_hash_sha256 == file_hash,
                InspectionImage.capture_time == capture_time,
            )
            .first()
        )

    @staticmethod
    def list_images(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        sample_id: Optional[int] = None,
        file_hash: Optional[str] = None,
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
        priority: int = 0,
    ) -> Tuple[InspectionTask, bool]:
        sample = db.query(Sample).filter(Sample.id == sample_id).first()
        if not sample:
            raise ValueError("Sample not found")

        if image_id:
            image = db.query(InspectionImage).filter(InspectionImage.id == image_id).first()
            if not image:
                raise ValueError("Image not found")

            existing_task = (
                db.query(InspectionTask)
                .filter(
                    InspectionTask.image_id == image_id,
                    InspectionTask.status.in_(["pending", "processing"]),
                )
                .first()
            )
            if existing_task:
                return existing_task, False

            completed_task = (
                db.query(InspectionTask)
                .filter(
                    InspectionTask.image_id == image_id,
                    InspectionTask.status == "completed",
                )
                .order_by(desc(InspectionTask.created_at))
                .first()
            )
            if completed_task:
                return completed_task, False
        else:
            existing_task = (
                db.query(InspectionTask)
                .filter(
                    InspectionTask.sample_id == sample_id,
                    InspectionTask.image_id.is_(None),
                    InspectionTask.status.in_(["pending", "processing"]),
                )
                .first()
            )
            if existing_task:
                return existing_task, False

        task_code = f"DET-{uuid.uuid4().hex[:12].upper()}"

        task_in = schemas.InspectionTaskCreate(
            task_code=task_code,
            sample_id=sample_id,
            image_id=image_id,
            status="pending",
            priority=priority,
        )

        task = InspectionTask(**task_in.model_dump())
        db.add(task)
        db.commit()
        db.refresh(task)

        await task_queue.submit(
            "microbe_detection",
            {
                "task_id": task_code,
                "image_id": image_id,
                "sample_id": sample_id,
                "task_db_id": task.id,
            },
            task_id=task_code,
        )

        return task, True

    @staticmethod
    def get_task(db: Session, task_id: int) -> Optional[InspectionTask]:
        return db.query(InspectionTask).filter(InspectionTask.id == task_id).first()

    @staticmethod
    def get_task_by_code(db: Session, task_code: str) -> Optional[InspectionTask]:
        return db.query(InspectionTask).filter(InspectionTask.task_code == task_code).first()

    @staticmethod
    def get_active_task_for_image(db: Session, image_id: int) -> Optional[InspectionTask]:
        return (
            db.query(InspectionTask)
            .filter(
                InspectionTask.image_id == image_id,
                InspectionTask.status.in_(["pending", "processing"]),
            )
            .first()
        )

    @staticmethod
    def list_tasks(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        sample_id: Optional[int] = None,
        image_id: Optional[int] = None,
        status: Optional[str] = None,
        review_status: Optional[str] = None,
    ) -> List[InspectionTask]:
        query = db.query(InspectionTask)
        if sample_id:
            query = query.filter(InspectionTask.sample_id == sample_id)
        if image_id:
            query = query.filter(InspectionTask.image_id == image_id)
        if status:
            query = query.filter(InspectionTask.status == status)
        if review_status:
            query = query.filter(InspectionTask.review_status == review_status)
        return query.order_by(desc(InspectionTask.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_tasks(
        db: Session,
        sample_id: Optional[int] = None,
        image_id: Optional[int] = None,
        status: Optional[str] = None,
        review_status: Optional[str] = None,
    ) -> int:
        query = db.query(InspectionTask)
        if sample_id:
            query = query.filter(InspectionTask.sample_id == sample_id)
        if image_id:
            query = query.filter(InspectionTask.image_id == image_id)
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
        review_comment: Optional[str] = None,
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
