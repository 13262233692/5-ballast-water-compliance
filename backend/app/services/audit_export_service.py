import os
import csv
import io
import json
import zipfile
import hashlib
import tempfile
import shutil
from datetime import datetime
from typing import Optional, List, Tuple, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_
from app.models import (
    AuditExportTask, AuditExportStatus,
    Sample, InspectionImage, InspectionTask,
    DischargeReport, DischargeReportItem,
    Voyage, Vessel, Tank
)
from app import schemas
from app.core.config import settings
from app.services.object_storage import object_storage
import uuid


def _ensure_export_dir():
    os.makedirs(settings.AUDIT_EXPORT_PATH, exist_ok=True)


def _sha256_of_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha256_of_file(file_path: str, chunk: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def _json_default(o):
    if isinstance(o, datetime):
        return o.isoformat()
    raise TypeError(f"Object of type {type(o).__name__} is not JSON serializable")


class AuditExportService:
    @staticmethod
    def create_task(
        db: Session,
        create_in: schemas.AuditExportCreate,
    ) -> AuditExportTask:
        voyage = db.query(Voyage).filter(Voyage.id == create_in.voyage_id).first()
        if not voyage:
            raise ValueError("Voyage not found")

        existing = (
            db.query(AuditExportTask)
            .filter(
                AuditExportTask.voyage_id == create_in.voyage_id,
                AuditExportTask.status.in_([AuditExportStatus.PENDING, AuditExportStatus.PROCESSING]),
            )
            .first()
        )
        if existing:
            return existing

        filters: Dict[str, Any] = {}
        if create_in.discharge_port:
            filters["discharge_port"] = create_in.discharge_port
        if create_in.start_time:
            filters["start_time"] = create_in.start_time.isoformat()
        if create_in.end_time:
            filters["end_time"] = create_in.end_time.isoformat()

        export_code = f"PSC-{uuid.uuid4().hex[:12].upper()}"
        task = AuditExportTask(
            export_code=export_code,
            voyage_id=create_in.voyage_id,
            request_by=create_in.request_by,
            filters=filters,
            status=AuditExportStatus.PENDING,
            progress_percent=0,
            max_retries=create_in.max_retries or settings.AUDIT_EXPORT_MAX_RETRIES,
            retry_count=0,
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        return task

    @staticmethod
    def retry_task(
        db: Session,
        task_id: int,
        request_by: Optional[str] = None,
    ) -> AuditExportTask:
        task = db.query(AuditExportTask).filter(AuditExportTask.id == task_id).first()
        if not task:
            raise ValueError("Export task not found")

        if task.retry_count >= task.max_retries:
            raise ValueError(f"已达到最大重试次数 ({task.max_retries})")

        if task.status not in (AuditExportStatus.FAILED,):
            if task.status in (AuditExportStatus.PENDING, AuditExportStatus.PROCESSING):
                return task
            raise ValueError(f"当前状态不允许重试: {task.status}")

        if request_by:
            task.request_by = request_by
        task.status = AuditExportStatus.PENDING
        task.progress_percent = 0
        task.error_message = None
        task.retry_count = task.retry_count + 1
        task.started_at = None
        task.completed_at = None
        if task.output_file_key:
            task.output_file_key = None
            task.output_file_size_bytes = None
            task.output_file_hash_sha256 = None

        db.commit()
        db.refresh(task)
        return task

    @staticmethod
    def get_task(db: Session, task_id: int) -> Optional[AuditExportTask]:
        return db.query(AuditExportTask).filter(AuditExportTask.id == task_id).first()

    @staticmethod
    def get_task_by_code(db: Session, export_code: str) -> Optional[AuditExportTask]:
        return db.query(AuditExportTask).filter(AuditExportTask.export_code == export_code).first()

    @staticmethod
    def list_tasks(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        voyage_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> List[AuditExportTask]:
        query = db.query(AuditExportTask)
        if voyage_id:
            query = query.filter(AuditExportTask.voyage_id == voyage_id)
        if status:
            query = query.filter(AuditExportTask.status == status)
        return query.order_by(desc(AuditExportTask.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_tasks(
        db: Session,
        voyage_id: Optional[int] = None,
        status: Optional[str] = None,
    ) -> int:
        query = db.query(AuditExportTask)
        if voyage_id:
            query = query.filter(AuditExportTask.voyage_id == voyage_id)
        if status:
            query = query.filter(AuditExportTask.status == status)
        return query.count()

    @staticmethod
    def get_output_file_path(task: AuditExportTask) -> Optional[str]:
        if not task.output_file_key:
            return None
        return os.path.join(settings.AUDIT_EXPORT_PATH, task.output_file_key)

    @staticmethod
    def _update_progress(db: Session, task: AuditExportTask, percent: int, **fields):
        task.progress_percent = max(0, min(100, percent))
        for k, v in fields.items():
            setattr(task, k, v)
        db.commit()

    @staticmethod
    async def execute_export(db: Session, task: AuditExportTask) -> bool:
        _ensure_export_dir()

        db.add(task)
        task.status = AuditExportStatus.PROCESSING
        task.started_at = datetime.utcnow()
        task.progress_percent = 0
        task.error_message = None
        db.commit()
        db.refresh(task)

        try:
            await AuditExportService._do_execute(db, task)

            db.add(task)
            task.status = AuditExportStatus.COMPLETED
            task.progress_percent = 100
            task.completed_at = datetime.utcnow()
            task.error_message = None
            db.commit()
            db.refresh(task)
            return True
        except Exception as e:
            db.rollback()
            db.add(task)
            task.status = AuditExportStatus.FAILED
            task.error_message = f"{type(e).__name__}: {str(e)}"
            task.completed_at = datetime.utcnow()
            db.commit()
            raise

    @staticmethod
    async def _do_execute(db: Session, task: AuditExportTask):
        voyage = db.query(Voyage).filter(Voyage.id == task.voyage_id).first()
        if not voyage:
            raise ValueError("Voyage not found")

        vessel = db.query(Vessel).filter(Vessel.id == voyage.vessel_id).first()
        filters = task.filters or {}

        sample_query = db.query(Sample).filter(Sample.voyage_id == task.voyage_id)

        if "start_time" in filters and filters["start_time"]:
            try:
                start_t = datetime.fromisoformat(filters["start_time"])
                sample_query = sample_query.filter(Sample.sampling_time >= start_t)
            except Exception:
                pass
        if "end_time" in filters and filters["end_time"]:
            try:
                end_t = datetime.fromisoformat(filters["end_time"])
                sample_query = sample_query.filter(Sample.sampling_time <= end_t)
            except Exception:
                pass

        samples = sample_query.all()
        sample_ids = [s.id for s in samples]

        AuditExportService._update_progress(
            db, task, 10,
            total_samples=len(samples),
        )

        image_query = db.query(InspectionImage).filter(InspectionImage.sample_id.in_(sample_ids or [-1]))
        images = image_query.all()

        AuditExportService._update_progress(
            db, task, 25,
            total_images=len(images),
        )

        report_query = db.query(DischargeReport).filter(DischargeReport.voyage_id == task.voyage_id)
        discharge_port = filters.get("discharge_port")
        if discharge_port:
            report_query = report_query.filter(DischargeReport.discharge_port == discharge_port)
        if "start_time" in filters and filters["start_time"]:
            try:
                start_t = datetime.fromisoformat(filters["start_time"])
                report_query = report_query.filter(DischargeReport.discharge_time >= start_t)
            except Exception:
                pass
        if "end_time" in filters and filters["end_time"]:
            try:
                end_t = datetime.fromisoformat(filters["end_time"])
                report_query = report_query.filter(DischargeReport.discharge_time <= end_t)
            except Exception:
                pass
        reports = report_query.all()

        AuditExportService._update_progress(
            db, task, 35,
            total_reports=len(reports),
        )

        image_hash_mismatches: List[Dict[str, Any]] = []
        manifest_images = []

        for img in images:
            stored_hash = img.file_hash_sha256
            actual_hash: Optional[str] = None
            try:
                content = await object_storage.download_file(img.image_key)
                if content:
                    actual_hash = _sha256_of_bytes(content)
            except Exception:
                actual_hash = None

            consistent = (actual_hash is not None) and (actual_hash == stored_hash)
            if not consistent:
                image_hash_mismatches.append({
                    "image_id": img.id,
                    "image_key": img.image_key,
                    "stored_sha256": stored_hash,
                    "actual_sha256": actual_hash,
                    "consistent": False,
                })

            manifest_images.append({
                "image_id": img.id,
                "sample_id": img.sample_id,
                "image_key": img.image_key,
                "file_name": img.file_name,
                "file_size_bytes": img.file_size_bytes,
                "sha256": stored_hash,
                "actual_sha256_verified": actual_hash,
                "hash_consistent": consistent,
                "capture_time": img.capture_time.isoformat() if img.capture_time else None,
                "uploaded_at": img.uploaded_at.isoformat() if img.uploaded_at else None,
            })

        AuditExportService._update_progress(db, task, 65)

        manifest = {
            "export_code": task.export_code,
            "generated_at": datetime.utcnow().isoformat(),
            "exporter": task.request_by or "system",
            "export_scope": {
                "voyage_id": voyage.id,
                "voyage_number": voyage.voyage_number,
                "vessel_imo": vessel.imo_number if vessel else None,
                "vessel_name": vessel.name if vessel else None,
                "filters_applied": filters,
            },
            "summary": {
                "total_samples": len(samples),
                "total_images": len(images),
                "total_reports": len(reports),
                "total_image_hash_mismatches": len(image_hash_mismatches),
                "missing_reports": 0,
            },
            "samples": [],
            "reports": [],
            "images": manifest_images,
            "image_hash_mismatches": image_hash_mismatches,
        }

        for s in samples:
            tank = db.query(Tank).filter(Tank.id == s.tank_id).first()
            img_count = sum(1 for i in images if i.sample_id == s.id)
            manifest["samples"].append({
                "sample_id": s.id,
                "sample_code": s.sample_code,
                "tank_id": s.tank_id,
                "tank_code": tank.tank_code if tank else None,
                "sampling_point": s.sampling_point,
                "sampling_time": s.sampling_time.isoformat() if s.sampling_time else None,
                "status": s.status,
                "microbe_count_estimate": s.microbe_count_estimate,
                "image_count": img_count,
            })

        AuditExportService._update_progress(db, task, 75)

        samples_without_report = set(s.id for s in samples)
        for r in reports:
            items = db.query(DischargeReportItem).filter(DischargeReportItem.report_id == r.id).all()
            item_sample_ids = set()
            manifest_items = []
            for it in items:
                item_sample_ids.add(it.sample_id)
                manifest_items.append({
                    "tank_id": it.tank_id,
                    "sample_id": it.sample_id,
                    "tank_code": it.tank_code,
                    "discharge_volume": it.discharge_volume,
                    "microbe_count": it.microbe_count,
                    "is_compliant": it.is_compliant,
                })
            samples_without_report -= item_sample_ids

            review_comments = []
            for it in items:
                imgs_for_sample = [i for i in images if i.sample_id == it.sample_id]
                for img in imgs_for_sample:
                    tasks = (
                        db.query(InspectionTask)
                        .filter(
                            InspectionTask.image_id == img.id,
                            InspectionTask.review_status.isnot(None),
                        )
                        .all()
                    )
                    for tk in tasks:
                        review_comments.append({
                            "image_id": img.id,
                            "task_id": tk.id,
                            "review_status": tk.review_status,
                            "reviewed_by": tk.reviewed_by,
                            "reviewed_at": tk.reviewed_at.isoformat() if tk.reviewed_at else None,
                            "review_comment": tk.review_comment,
                        })

            manifest["reports"].append({
                "report_id": r.id,
                "report_number": r.report_number,
                "discharge_port": r.discharge_port,
                "discharge_port_code": r.discharge_port_code,
                "discharge_time": r.discharge_time.isoformat() if r.discharge_time else None,
                "status": r.status,
                "compliance_result": r.compliance_result,
                "compliance_details": r.compliance_details,
                "total_discharge_volume": r.total_discharge_volume,
                "submitted_by": r.submitted_by,
                "submitted_at": r.submitted_at.isoformat() if r.submitted_at else None,
                "approved_by": r.approved_by,
                "approved_at": r.approved_at.isoformat() if r.approved_at else None,
                "remark": r.remark,
                "items": manifest_items,
                "review_comments": review_comments,
            })

        manifest["summary"]["missing_reports"] = len(samples_without_report)
        manifest["samples_missing_report"] = list(samples_without_report)

        AuditExportService._update_progress(db, task, 85)

        reports_csv = io.StringIO()
        rc_writer = csv.writer(reports_csv)
        rc_writer.writerow([
            "report_number", "discharge_port", "discharge_port_code", "discharge_time", "status",
            "compliance_result", "total_discharge_volume", "sample_id",
            "tank_code", "discharge_volume_item", "microbe_count", "is_compliant",
            "submitted_by", "submitted_at", "approved_by", "approved_at", "remark",
        ])
        for r_entry in manifest["reports"]:
            if not r_entry["items"]:
                rc_writer.writerow([
                    r_entry["report_number"], r_entry["discharge_port"],
                    r_entry.get("discharge_port_code"),
                    r_entry["discharge_time"], r_entry["status"],
                    r_entry["compliance_result"], r_entry["total_discharge_volume"],
                    "", "", "", "", "",
                    r_entry["submitted_by"], r_entry["submitted_at"],
                    r_entry["approved_by"], r_entry["approved_at"],
                    r_entry["remark"],
                ])
            else:
                for it in r_entry["items"]:
                    rc_writer.writerow([
                        r_entry["report_number"], r_entry["discharge_port"],
                        r_entry.get("discharge_port_code"),
                        r_entry["discharge_time"], r_entry["status"],
                        r_entry["compliance_result"], r_entry["total_discharge_volume"],
                        it["sample_id"], it["tank_code"], it["discharge_volume"],
                        it["microbe_count"], it["is_compliant"],
                        r_entry["submitted_by"], r_entry["submitted_at"],
                        r_entry["approved_by"], r_entry["approved_at"],
                        r_entry["remark"],
                    ])

        img_csv = io.StringIO()
        img_writer = csv.writer(img_csv)
        img_writer.writerow([
            "image_id", "sample_id", "image_key", "file_name", "file_size_bytes",
            "stored_sha256", "actual_sha256_verified", "hash_consistent",
            "capture_time", "uploaded_at",
        ])
        for img_entry in manifest_images:
            img_writer.writerow([
                img_entry["image_id"], img_entry["sample_id"], img_entry["image_key"],
                img_entry["file_name"], img_entry["file_size_bytes"],
                img_entry["sha256"], img_entry["actual_sha256_verified"],
                img_entry["hash_consistent"],
                img_entry["capture_time"], img_entry["uploaded_at"],
            ])

        AuditExportService._update_progress(db, task, 92)

        final_path, file_hash, file_size = await AuditExportService._atomic_build_zip(
            task=task,
            manifest=manifest,
            reports_csv_content=reports_csv.getvalue().encode("utf-8-sig"),
            image_hashes_csv_content=img_csv.getvalue().encode("utf-8-sig"),
        )

        rel_key = os.path.basename(final_path)

        db.add(task)
        task.output_file_key = rel_key
        task.output_file_size_bytes = file_size
        task.output_file_hash_sha256 = file_hash
        db.commit()
        db.refresh(task)

    @staticmethod
    async def _atomic_build_zip(
        task: AuditExportTask,
        manifest: Dict[str, Any],
        reports_csv_content: bytes,
        image_hashes_csv_content: bytes,
    ) -> Tuple[str, str, int]:
        export_dir = settings.AUDIT_EXPORT_PATH
        _ensure_export_dir()

        final_filename = f"{task.export_code}.zip"
        final_path = os.path.join(export_dir, final_filename)

        temp_dir = tempfile.mkdtemp(prefix=f"psc_{task.export_code}_", dir=export_dir)
        partial_path = os.path.join(temp_dir, f"{task.export_code}.part.zip")
        try:
            with zipfile.ZipFile(partial_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
                manifest_bytes = json.dumps(manifest, ensure_ascii=False, indent=2, default=_json_default).encode("utf-8")
                zf.writestr("manifest.json", manifest_bytes)
                zf.writestr("reports.csv", reports_csv_content)
                zf.writestr("image_hashes.csv", image_hashes_csv_content)

            file_hash = _sha256_of_file(partial_path)
            file_size = os.path.getsize(partial_path)

            shutil.move(partial_path, final_path)
            return final_path, file_hash, file_size
        finally:
            try:
                shutil.rmtree(temp_dir, ignore_errors=True)
            except Exception:
                pass

    @staticmethod
    async def handle_export_task(db: Session, task_id: int, task_db_id: int):
        task = db.query(AuditExportTask).filter(AuditExportTask.id == task_db_id).first()
        if not task:
            task = db.query(AuditExportTask).filter(AuditExportTask.export_code == task_id).first()
        if not task:
            return

        if task.status in (AuditExportStatus.COMPLETED, AuditExportStatus.PROCESSING):
            return

        try:
            await AuditExportService.execute_export(db, task)
        except Exception as e:
            db.add(task)
            task.status = AuditExportStatus.FAILED
            task.error_message = f"{type(e).__name__}: {str(e)}"
            task.completed_at = datetime.utcnow()
            db.commit()
            raise
