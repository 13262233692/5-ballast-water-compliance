import asyncio
import json
import os as _os
import time
import zipfile
import hashlib
from unittest.mock import patch
from datetime import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import (
    Base, Vessel, Voyage, Tank, Sample, InspectionImage, InspectionTask,
    DischargeReport, DischargeReportItem, AuditExportStatus
)
from app import schemas
from app.services.audit_export_service import AuditExportService
from app.services.discharge_service import DischargeReportService
from app.services.inspection_service import InspectionService
from app.services.object_storage import object_storage
from app.core.config import settings

TEST_DATABASE_URL = "sqlite:///./test.db"


class TestAuditExport:
    async def _bootstrap_voyage(self, db, sample_count=3, images_per_sample=5, gen_reports=True):
        vessel = Vessel(imo_number=f"PSC{id(self)}", name="PSC抽检测试船")
        db.add(vessel)
        db.commit()
        db.refresh(vessel)

        voyage = Voyage(vessel_id=vessel.id, voyage_number=f"PSC-{id(self)}")
        db.add(voyage)
        db.commit()
        db.refresh(voyage)

        for idx in range(sample_count):
            tank = Tank(
                vessel_id=vessel.id,
                tank_code=f"PSC-T{idx:03d}",
                capacity_cubic_meters=1000 + idx * 10,
            )
            db.add(tank)
            db.commit()
            db.refresh(tank)

            sample = Sample(
                sample_code=f"PSC-S{idx:03d}",
                vessel_id=vessel.id,
                voyage_id=voyage.id,
                tank_id=tank.id,
                sampling_point="压载水入口",
                sampling_time=datetime(2025, 6, 15, 10, idx, 0),
                status="analyzed",
                microbe_count_estimate=8 + idx,
            )
            db.add(sample)
            db.commit()
            db.refresh(sample)

            for j in range(images_per_sample):
                content = f"image-bytes-sample-{sample.id}-img-{j}".encode("utf-8") * 32
                await InspectionService.upload_image(
                    db, sample.id, content,
                    f"img_{sample.id}_{j}.jpg", "image/jpeg",
                    "tester", "400x", "CAM-01",
                    datetime(2025, 6, 15, 10, idx, 30 + j),
                )

        if gen_reports:
            samples = db.query(Sample).filter(Sample.voyage_id == voyage.id).all()
            for s in samples:
                tank = db.query(Tank).filter(Tank.id == s.tank_id).first()
                report_number = f"DR-PSC-{voyage.id}-{s.id}"
                report_in = schemas.DischargeReportCreate(
                    report_number=report_number,
                    vessel_id=vessel.id,
                    voyage_id=voyage.id,
                    discharge_port="新加坡港",
                    discharge_port_code="SGSIN",
                    discharge_time=datetime(2025, 6, 16, 8, 0, 0),
                    total_discharge_volume=tank.capacity_cubic_meters if tank else 0,
                    status="submitted",
                    submitted_by="Officer A",
                    compliance_result=True,
                    report_items=[
                        schemas.DischargeReportItemCreate(
                            tank_id=s.tank_id,
                            sample_id=s.id,
                            tank_code=tank.tank_code if tank else "",
                            discharge_volume=tank.capacity_cubic_meters if tank else 0,
                            microbe_count=s.microbe_count_estimate or 0,
                            is_compliant=True,
                        )
                    ],
                )
                DischargeReportService.create_report(db, report_in)

        db.commit()
        return voyage

    def test_export_generates_valid_zip_with_all_files(self):
        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()
            try:
                voyage = await self._bootstrap_voyage(db, sample_count=3, images_per_sample=4)

                create_in = schemas.AuditExportCreate(
                    voyage_id=voyage.id,
                    discharge_port="新加坡港",
                    request_by="Inspector-01",
                )
                task = AuditExportService.create_task(db, create_in)
                ok = await AuditExportService.execute_export(db, task)
                assert ok is True
                task = AuditExportService.get_task(db, task.id)
                assert task.status == "completed"
                assert task.progress_percent == 100
                assert task.total_samples == 3
                assert task.total_reports == 3
                assert task.total_images == 12
                assert task.output_file_key
                assert task.output_file_size_bytes and task.output_file_size_bytes > 0
                assert task.output_file_hash_sha256

                file_path = AuditExportService.get_output_file_path(task)
                assert file_path
                assert _os.path.exists(file_path)
                assert zipfile.is_zipfile(file_path)

                with zipfile.ZipFile(file_path, "r") as zf:
                    names = set(zf.namelist())
                    assert {"manifest.json", "reports.csv", "image_hashes.csv"} <= names

                    manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                    assert manifest["export_code"] == task.export_code
                    assert manifest["summary"]["total_samples"] == 3
                    assert manifest["summary"]["total_reports"] == 3
                    assert manifest["summary"]["total_images"] == 12
                    assert len(manifest["samples"]) == 3
                    assert len(manifest["reports"]) == 3
                    assert len(manifest["images"]) == 12

                    reports_csv = zf.read("reports.csv").decode("utf-8-sig")
                    assert "report_number" in reports_csv
                    assert "discharge_port" in reports_csv
                    assert "SGSIN" in reports_csv

                    img_csv = zf.read("image_hashes.csv").decode("utf-8-sig")
                    assert "stored_sha256" in img_csv
                    assert "hash_consistent" in img_csv

                assert task.output_file_hash_sha256
                h = hashlib.sha256()
                with open(file_path, "rb") as f:
                    for chunk in iter(lambda: f.read(65536), b""):
                        h.update(chunk)
                assert h.hexdigest() == task.output_file_hash_sha256
            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())

    def test_export_reports_filter_by_discharge_port_and_time(self):
        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()
            try:
                voyage = await self._bootstrap_voyage(db, sample_count=2, images_per_sample=2)

                t1 = AuditExportService.create_task(db, schemas.AuditExportCreate(
                    voyage_id=voyage.id,
                    discharge_port="新加坡港",
                    start_time=datetime(2025, 6, 1),
                    end_time=datetime(2025, 6, 30),
                ))
                await AuditExportService.execute_export(db, t1)
                t1 = AuditExportService.get_task(db, t1.id)
                assert t1.status == "completed"
                assert t1.total_reports == 2

                t2 = AuditExportService.create_task(db, schemas.AuditExportCreate(
                    voyage_id=voyage.id,
                    discharge_port="不存在港口",
                ))
                await AuditExportService.execute_export(db, t2)
                t2 = AuditExportService.get_task(db, t2.id)
                assert t2.status == "completed"
                assert t2.total_reports == 0
            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())

    def test_export_missing_discharge_report_detected(self):
        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()
            try:
                voyage = await self._bootstrap_voyage(db, sample_count=4, images_per_sample=2, gen_reports=False)

                samples = db.query(Sample).filter(Sample.voyage_id == voyage.id).order_by(Sample.id).all()
                tank = db.query(Tank).filter(Tank.id == samples[0].tank_id).first()
                DischargeReportService.create_report(db, schemas.DischargeReportCreate(
                    report_number=f"DR-PART-{voyage.id}",
                    vessel_id=samples[0].vessel_id,
                    voyage_id=voyage.id,
                    discharge_port="部分申报港",
                    discharge_time=datetime(2025, 6, 16, 8, 0, 0),
                    total_discharge_volume=tank.capacity_cubic_meters if tank else 0,
                    status="submitted",
                    report_items=[
                        schemas.DischargeReportItemCreate(
                            tank_id=samples[0].tank_id,
                            sample_id=samples[0].id,
                            tank_code=tank.tank_code if tank else "",
                            discharge_volume=tank.capacity_cubic_meters if tank else 0,
                            microbe_count=samples[0].microbe_count_estimate or 0,
                            is_compliant=True,
                        )
                    ],
                ))

                create_in = schemas.AuditExportCreate(voyage_id=voyage.id)
                task = AuditExportService.create_task(db, create_in)
                await AuditExportService.execute_export(db, task)
                task = AuditExportService.get_task(db, task.id)
                assert task.status == "completed"

                file_path = AuditExportService.get_output_file_path(task)
                with zipfile.ZipFile(file_path, "r") as zf:
                    manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                    assert manifest["summary"]["missing_reports"] == 3
                    assert len(manifest["samples_missing_report"]) == 3
            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())

    def test_export_image_hash_mismatch_detected(self):
        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()
            try:
                voyage = await self._bootstrap_voyage(db, sample_count=1, images_per_sample=2, gen_reports=False)

                images = (
                    db.query(InspectionImage)
                    .join(Sample, InspectionImage.sample_id == Sample.id)
                    .filter(Sample.voyage_id == voyage.id)
                    .order_by(InspectionImage.id)
                    .all()
                )
                assert len(images) == 2

                tampered_key = images[1].image_key
                tampered_content = b"this is completely different content that will change the sha256"
                await object_storage.upload_file(tampered_key, tampered_content)

                create_in = schemas.AuditExportCreate(voyage_id=voyage.id)
                task = AuditExportService.create_task(db, create_in)
                await AuditExportService.execute_export(db, task)
                task = AuditExportService.get_task(db, task.id)
                assert task.status == "completed"

                file_path = AuditExportService.get_output_file_path(task)
                with zipfile.ZipFile(file_path, "r") as zf:
                    manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
                    assert manifest["summary"]["total_image_hash_mismatches"] == 1
                    assert len(manifest["image_hash_mismatches"]) == 1
                    assert manifest["image_hash_mismatches"][0]["image_id"] == images[1].id
                    assert manifest["image_hash_mismatches"][0]["consistent"] is False

                    img_csv = zf.read("image_hashes.csv").decode("utf-8-sig")
                    lines = [ln for ln in img_csv.strip().splitlines() if ln]
                    assert len(lines) == 3
                    false_count = sum(1 for ln in lines if "False" in ln)
                    assert false_count == 1
            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())

    def test_export_large_batch_images_performance(self):
        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()
            try:
                voyage = await self._bootstrap_voyage(db, sample_count=5, images_per_sample=10, gen_reports=False)

                create_in = schemas.AuditExportCreate(voyage_id=voyage.id)
                task = AuditExportService.create_task(db, create_in)

                t0 = time.perf_counter()
                await AuditExportService.execute_export(db, task)
                dt = time.perf_counter() - t0

                task = AuditExportService.get_task(db, task.id)
                assert task.status == "completed"
                assert task.total_samples == 5
                assert task.total_images == 50
                assert task.total_reports == 0
                assert dt < 120.0
            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())

    def test_export_failure_can_be_retried_and_produces_no_half_file(self):
        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()
            try:
                voyage = await self._bootstrap_voyage(db, sample_count=2, images_per_sample=2)

                create_in = schemas.AuditExportCreate(voyage_id=voyage.id, max_retries=3)
                task = AuditExportService.create_task(db, create_in)
                first_id = task.id

                async def failing(*a, **kw):
                    raise RuntimeError("模拟磁盘写入失败")

                with patch.object(AuditExportService, "_atomic_build_zip", side_effect=failing):
                    try:
                        await AuditExportService.execute_export(db, task)
                    except Exception:
                        pass

                task = AuditExportService.get_task(db, first_id)
                assert task.status == "failed"
                assert task.retry_count == 0
                assert task.output_file_key is None
                assert task.progress_percent >= 85
                assert "RuntimeError" in (task.error_message or "")

                export_dir = settings.AUDIT_EXPORT_PATH
                leftovers = []
                if _os.path.isdir(export_dir):
                    for fn in _os.listdir(export_dir):
                        fp_full = _os.path.join(export_dir, fn)
                        if not _os.path.isfile(fp_full):
                            continue
                        if fn.endswith(".part.zip") or fn.endswith(".tmp"):
                            leftovers.append(fn)
                assert len(leftovers) == 0, f"存在半包残留文件: {leftovers}"

                task2 = AuditExportService.retry_task(db, first_id, request_by="retry-officer")
                assert task2.id == first_id
                assert task2.retry_count == 1
                assert task2.status == "pending"
                assert task2.error_message is None

                await AuditExportService.execute_export(db, task2)
                task2 = AuditExportService.get_task(db, first_id)
                assert task2.status == "completed"
                fp = AuditExportService.get_output_file_path(task2)
                assert fp and _os.path.exists(fp)
                assert zipfile.is_zipfile(fp)
            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())

    def test_export_max_retries_blocked(self):
        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()
            try:
                voyage = await self._bootstrap_voyage(db, sample_count=1, images_per_sample=1, gen_reports=False)
                create_in = schemas.AuditExportCreate(voyage_id=voyage.id, max_retries=2)
                task = AuditExportService.create_task(db, create_in)
                task.status = AuditExportStatus.FAILED
                task.retry_count = 2
                db.commit()

                with pytest.raises(ValueError, match="最大重试次数"):
                    AuditExportService.retry_task(db, task.id)
            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())
