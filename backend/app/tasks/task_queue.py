import asyncio
import uuid
import random
import threading
from datetime import datetime
from typing import Dict, Callable, Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.core.database import SessionLocal
from app.models import InspectionTask, Sample, InspectionImage, AuditExportTask
from app.core.config import settings
from app.services.audit_export_service import AuditExportService


_sample_locks = {}
_sample_lock_semaphore = threading.Semaphore(1)


def _get_sample_lock(sample_id: int) -> threading.Lock:
    with _sample_lock_semaphore:
        if sample_id not in _sample_locks:
            _sample_locks[sample_id] = threading.Lock()
        return _sample_locks[sample_id]


class TaskQueue:
    def __init__(self, max_workers: int = 4, max_size: int = 100):
        self.max_workers = max_workers
        self.max_size = max_size
        self._queue: Optional[asyncio.Queue] = None
        self.workers: List[asyncio.Task] = []
        self.is_running = False
        self.task_handlers: Dict[str, Callable] = {}
        self._in_flight: set = set()
        self._in_flight_lock = threading.Lock()

    @property
    def queue(self) -> asyncio.Queue:
        if self._queue is None:
            self._queue = asyncio.Queue(maxsize=self.max_size)
        return self._queue

    def register_handler(self, task_type: str, handler: Callable):
        self.task_handlers[task_type] = handler

    def _is_task_in_flight(self, task_id: str) -> bool:
        with self._in_flight_lock:
            return task_id in self._in_flight

    def _mark_in_flight(self, task_id: str) -> bool:
        with self._in_flight_lock:
            if task_id in self._in_flight:
                return False
            self._in_flight.add(task_id)
            return True

    def _unmark_in_flight(self, task_id: str):
        with self._in_flight_lock:
            self._in_flight.discard(task_id)

    async def start(self):
        if self.is_running:
            return
        self.is_running = True
        _ = self.queue
        for i in range(self.max_workers):
            worker = asyncio.create_task(self._worker(f"worker-{i}"))
            self.workers.append(worker)

    async def stop(self):
        self.is_running = False
        for worker in self.workers:
            worker.cancel()
        self.workers.clear()

    async def submit(self, task_type: str, task_data: dict, task_id: Optional[str] = None) -> str:
        if not task_id:
            task_id = str(uuid.uuid4())

        if not self._mark_in_flight(task_id):
            return task_id

        task_item = {
            "task_id": task_id,
            "task_type": task_type,
            "task_data": task_data,
            "submitted_at": datetime.utcnow().isoformat()
        }
        try:
            await self.queue.put(task_item)
        except Exception:
            self._unmark_in_flight(task_id)
            raise
        return task_id

    async def _worker(self, worker_id: str):
        while self.is_running:
            try:
                task_item = await self.queue.get()
                task_id = task_item["task_id"]
                task_type = task_item["task_type"]
                try:
                    handler = self.task_handlers.get(task_type)
                    if handler:
                        try:
                            await handler(task_item["task_data"])
                        except Exception as e:
                            print(f"Worker {worker_id} error handling task {task_item['task_id']}: {e}")
                    else:
                        print(f"Worker {worker_id}: no handler for task type {task_type}")
                finally:
                    self._unmark_in_flight(task_id)
                    self.queue.task_done()
            except asyncio.CancelledError:
                break
            except Exception as e:
                print(f"Worker {worker_id} error: {e}")


task_queue = TaskQueue(
    max_workers=settings.TASK_QUEUE_MAX_WORKERS,
    max_size=settings.TASK_QUEUE_MAX_SIZE
)


async def microbe_detection_handler(task_data: dict):
    task_id = task_data.get("task_id")
    image_id = task_data.get("image_id")
    sample_id = task_data.get("sample_id")
    task_db_id = task_data.get("task_db_id")

    db = SessionLocal()
    try:
        task = db.query(InspectionTask).filter(InspectionTask.task_code == task_id).first()
        if not task and task_db_id:
            task = db.query(InspectionTask).filter(InspectionTask.id == task_db_id).first()

        if not task:
            return

        if task.status in ("completed", "failed"):
            return

        task.status = "processing"
        task.started_at = datetime.utcnow()
        db.commit()

        await asyncio.sleep(random.uniform(0.1, 0.5))

        microbe_count = random.randint(0, 50)
        quality_score = round(random.uniform(30.0, 95.0), 1)

        detection_details = []
        for i in range(min(microbe_count, 20)):
            detection_details.append({
                "id": i,
                "type": random.choice(["bacteria", "algae", "protozoa", "unknown"]),
                "confidence": round(random.uniform(0.5, 0.99), 2),
                "position": {
                    "x": random.randint(0, 1000),
                    "y": random.randint(0, 800),
                    "width": random.randint(5, 50),
                    "height": random.randint(5, 50)
                }
            })

        task.status = "completed"
        task.microbe_count = microbe_count
        task.image_quality_score = quality_score
        task.detection_details = detection_details
        task.completed_at = datetime.utcnow()

        sample = db.query(Sample).filter(Sample.id == sample_id).first()
        if sample:
            sample_lock = _get_sample_lock(sample_id)
            with sample_lock:
                sample = db.query(Sample).filter(Sample.id == sample_id).first()
                if sample:
                    completed_tasks = (
                        db.query(InspectionTask)
                        .filter(
                            InspectionTask.sample_id == sample_id,
                            InspectionTask.status == "completed",
                        )
                        .order_by(desc(InspectionTask.completed_at))
                        .all()
                    )

                    if completed_tasks:
                        counts = [t.microbe_count for t in completed_tasks if t.microbe_count is not None]
                        if counts:
                            sample.microbe_count_estimate = max(counts)

                    if sample.status == "collected" or sample.status == "in_analysis":
                        sample.status = "analyzed"

        db.commit()

    except Exception as e:
        try:
            task_q = None
            if task_db_id:
                task_q = db.query(InspectionTask).filter(InspectionTask.id == task_db_id).first()
            if not task_q and task_id:
                task_q = db.query(InspectionTask).filter(InspectionTask.task_code == task_id).first()
            if task_q:
                task_q.status = "failed"
                task_q.error_message = str(e)
                db.commit()
        except Exception:
            pass
    finally:
        db.close()


async def audit_export_handler(task_data: dict):
    export_code = task_data.get("task_id") or task_data.get("export_code")
    task_db_id = task_data.get("task_db_id")

    db = SessionLocal()
    try:
        await AuditExportService.handle_export_task(db, export_code, task_db_id)
    except Exception as e:
        task = None
        if task_db_id:
            task = db.query(AuditExportTask).filter(AuditExportTask.id == task_db_id).first()
        if not task and export_code:
            task = db.query(AuditExportTask).filter(AuditExportTask.export_code == export_code).first()
        if task and task.status != "completed":
            task.status = "failed"
            task.error_message = f"{type(e).__name__}: {str(e)}"
            task.completed_at = datetime.utcnow()
            db.commit()
    finally:
        db.close()


task_queue.register_handler("microbe_detection", microbe_detection_handler)
task_queue.register_handler("audit_export", audit_export_handler)

