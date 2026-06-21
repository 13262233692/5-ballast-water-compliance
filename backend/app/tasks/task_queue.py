import asyncio
import uuid
import random
from datetime import datetime
from typing import Dict, Callable, Optional, List
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models import InspectionTask, Sample, InspectionImage
from app.core.config import settings


class TaskQueue:
    def __init__(self, max_workers: int = 4, max_size: int = 100):
        self.max_workers = max_workers
        self.max_size = max_size
        self._queue: Optional[asyncio.Queue] = None
        self.workers: List[asyncio.Task] = []
        self.is_running = False
        self.task_handlers: Dict[str, Callable] = {}

    @property
    def queue(self) -> asyncio.Queue:
        if self._queue is None:
            self._queue = asyncio.Queue(maxsize=self.max_size)
        return self._queue

    def register_handler(self, task_type: str, handler: Callable):
        self.task_handlers[task_type] = handler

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
        task_item = {
            "task_id": task_id,
            "task_type": task_type,
            "task_data": task_data,
            "submitted_at": datetime.utcnow().isoformat()
        }
        await self.queue.put(task_item)
        return task_id

    async def _worker(self, worker_id: str):
        while self.is_running:
            try:
                task_item = await self.queue.get()
                task_type = task_item["task_type"]
                handler = self.task_handlers.get(task_type)
                if handler:
                    try:
                        await handler(task_item["task_data"])
                    except Exception as e:
                        print(f"Worker {worker_id} error handling task {task_item['task_id']}: {e}")
                else:
                    print(f"Worker {worker_id}: no handler for task type {task_type}")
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

    db = SessionLocal()
    try:
        task = db.query(InspectionTask).filter(InspectionTask.task_code == task_id).first()
        if not task:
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
            sample.status = "analyzed"
            sample.microbe_count_estimate = microbe_count

        db.commit()

    except Exception as e:
        task = db.query(InspectionTask).filter(InspectionTask.task_code == task_id).first()
        if task:
            task.status = "failed"
            task.error_message = str(e)
            db.commit()
    finally:
        db.close()


task_queue.register_handler("microbe_detection", microbe_detection_handler)
