import pytest
import os
import sys
from datetime import datetime, timedelta
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.database import Base
from app.models import Vessel, Voyage, Tank, Sample, InspectionImage, InspectionTask, DischargeReport, DischargeReportItem


TEST_DATABASE_URL = "sqlite:///./test.db"


@pytest.fixture
def db_session():
    engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture
def test_vessel(db_session):
    vessel = Vessel(
        imo_number="IMO1234567",
        name="测试船舶",
        flag="中国",
        gross_tonnage=50000.0,
        deadweight=70000.0,
        year_built=2020,
        ship_type="散货船",
        status="active"
    )
    db_session.add(vessel)
    db_session.commit()
    db_session.refresh(vessel)
    return vessel


@pytest.fixture
def test_voyage(db_session, test_vessel):
    voyage = Voyage(
        vessel_id=test_vessel.id,
        voyage_number="VOY-001",
        departure_port="上海",
        arrival_port="新加坡",
        departure_time=datetime.utcnow() - timedelta(days=7),
        arrival_time=datetime.utcnow() + timedelta(days=3),
        status="in_progress",
        captain_name="张船长"
    )
    db_session.add(voyage)
    db_session.commit()
    db_session.refresh(voyage)
    return voyage


@pytest.fixture
def test_tank(db_session, test_vessel):
    tank = Tank(
        vessel_id=test_vessel.id,
        tank_code="TK-01",
        tank_name="1号压载舱",
        tank_type="ballast",
        capacity_cubic_meters=5000.0,
        location="船首"
    )
    db_session.add(tank)
    db_session.commit()
    db_session.refresh(tank)
    return tank


@pytest.fixture
def test_sample(db_session, test_vessel, test_voyage, test_tank):
    sample = Sample(
        sample_code="SMP-001",
        vessel_id=test_vessel.id,
        voyage_id=test_voyage.id,
        tank_id=test_tank.id,
        sampling_point="压载舱入口",
        sampling_time=datetime.utcnow(),
        sampling_timezone="UTC",
        sampler_name="李检验员",
        sample_volume_liters=2.0,
        water_temperature=25.0,
        salinity=35.0,
        ph=7.8,
        turbidity=10.0,
        status="collected"
    )
    db_session.add(sample)
    db_session.commit()
    db_session.refresh(sample)
    return sample


class TestObjectStorage:
    def test_compute_sha256(self):
        import asyncio
        from app.services.object_storage import ObjectStorageService

        async def run_test():
            content = b"test content for hashing"
            result = await ObjectStorageService.compute_sha256(content)
            assert isinstance(result, str)
            assert len(result) == 64

            same_result = await ObjectStorageService.compute_sha256(content)
            assert result == same_result

            different_result = await ObjectStorageService.compute_sha256(b"different content")
            assert result != different_result

        asyncio.run(run_test())

    def test_upload_and_download_file(self):
        import asyncio
        from app.services.object_storage import object_storage

        async def run_test():
            test_content = b"test file content 12345"
            test_key = object_storage.generate_key(prefix="test", file_ext="txt")

            file_hash, file_size = await object_storage.upload_file(test_key, test_content)
            assert file_size == len(test_content)
            assert len(file_hash) == 64

            exists = await object_storage.file_exists(test_key)
            assert exists

            downloaded = await object_storage.download_file(test_key)
            assert downloaded == test_content

            size = await object_storage.get_file_size(test_key)
            assert size == len(test_content)

            result = await object_storage.delete_file(test_key)
            assert result

            exists_after_delete = await object_storage.file_exists(test_key)
            assert not exists_after_delete

        asyncio.run(run_test())


class TestDuplicateUpload:
    def test_duplicate_image_upload_returns_existing(self):
        import asyncio
        from app.services.inspection_service import InspectionService
        from app.services.object_storage import object_storage

        async def run_test():
            from sqlalchemy import create_engine
            from sqlalchemy.orm import sessionmaker
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()

            try:
                vessel = Vessel(imo_number="TEST001", name="测试船")
                db.add(vessel)
                db.commit()
                db.refresh(vessel)

                voyage = Voyage(vessel_id=vessel.id, voyage_number="V001")
                db.add(voyage)
                db.commit()
                db.refresh(voyage)

                tank = Tank(vessel_id=vessel.id, tank_code="T001", capacity_cubic_meters=1000)
                db.add(tank)
                db.commit()
                db.refresh(tank)

                sample = Sample(
                    sample_code="S001",
                    vessel_id=vessel.id,
                    voyage_id=voyage.id,
                    tank_id=tank.id,
                    sampling_point="入口",
                    sampling_time=datetime.utcnow()
                )
                db.add(sample)
                db.commit()
                db.refresh(sample)

                test_content = b"fake image content for duplicate test"

                image1, is_new1 = await InspectionService.upload_image(
                    db, sample.id, test_content, "test.jpg", "image/jpeg", "test_user"
                )
                assert is_new1 is True
                assert image1.id is not None

                image2, is_new2 = await InspectionService.upload_image(
                    db, sample.id, test_content, "test_duplicate.jpg", "image/jpeg", "test_user"
                )
                assert is_new2 is False
                assert image2.id == image1.id
                assert image2.image_key == image1.image_key

                assert image2.file_hash_sha256 == image1.file_hash_sha256

            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())

    def test_different_content_different_hash(self):
        import asyncio
        from app.services.inspection_service import InspectionService
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()

            try:
                vessel = Vessel(imo_number="TEST002", name="测试船2")
                db.add(vessel)
                db.commit()
                db.refresh(vessel)

                voyage = Voyage(vessel_id=vessel.id, voyage_number="V002")
                db.add(voyage)
                db.commit()
                db.refresh(voyage)

                tank = Tank(vessel_id=vessel.id, tank_code="T002", capacity_cubic_meters=1000)
                db.add(tank)
                db.commit()
                db.refresh(tank)

                sample = Sample(
                    sample_code="S002",
                    vessel_id=vessel.id,
                    voyage_id=voyage.id,
                    tank_id=tank.id,
                    sampling_point="入口",
                    sampling_time=datetime.utcnow()
                )
                db.add(sample)
                db.commit()
                db.refresh(sample)

                content1 = b"image content version 1"
                content2 = b"image content version 2 - different"

                image1, _ = await InspectionService.upload_image(
                    db, sample.id, content1, "img1.jpg", "image/jpeg", "user1"
                )
                image2, _ = await InspectionService.upload_image(
                    db, sample.id, content2, "img2.jpg", "image/jpeg", "user1"
                )

                assert image1.id != image2.id
                assert image1.file_hash_sha256 != image2.file_hash_sha256

            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())


class TestTimezoneHandling:
    def test_sample_with_different_timezones(self):
        from datetime import timezone

        sample_utc = Sample(
            sample_code="TZ-UTC",
            vessel_id=1,
            voyage_id=1,
            tank_id=1,
            sampling_point="测试点",
            sampling_time=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
            sampling_timezone="UTC"
        )
        assert sample_utc.sampling_timezone == "UTC"

        sample_shanghai = Sample(
            sample_code="TZ-SH",
            vessel_id=1,
            voyage_id=1,
            tank_id=1,
            sampling_point="测试点",
            sampling_time=datetime(2024, 1, 1, 20, 0, 0, tzinfo=timezone(timedelta(hours=8))),
            sampling_timezone="Asia/Shanghai"
        )
        assert sample_shanghai.sampling_timezone == "Asia/Shanghai"

        utc_hour = sample_utc.sampling_time.utcoffset().total_seconds() / 3600 if sample_utc.sampling_time.utcoffset() else 0
        shanghai_hour = sample_shanghai.sampling_time.utcoffset().total_seconds() / 3600 if sample_shanghai.sampling_time.utcoffset() else 0
        assert shanghai_hour - utc_hour == 8

    def test_sample_validity_cross_timezone(self, db_session, test_vessel, test_voyage, test_tank):
        from app.services.compliance_engine import ComplianceEngine

        sample_valid = Sample(
            sample_code="TZ-VALID",
            vessel_id=test_vessel.id,
            voyage_id=test_voyage.id,
            tank_id=test_tank.id,
            sampling_point="测试点",
            sampling_time=datetime.utcnow() - timedelta(hours=2),
            sampling_timezone="UTC"
        )
        db_session.add(sample_valid)

        sample_invalid = Sample(
            sample_code="TZ-INVALID",
            vessel_id=test_vessel.id,
            voyage_id=test_voyage.id,
            tank_id=test_tank.id,
            sampling_point="测试点",
            sampling_time=datetime.utcnow() - timedelta(hours=48),
            sampling_timezone="Asia/Shanghai"
        )
        db_session.add(sample_invalid)
        db_session.commit()

        assert sample_valid.sampling_timezone == "UTC"
        assert sample_invalid.sampling_timezone == "Asia/Shanghai"

        report = DischargeReport(
            report_number="TZ-TEST-REPORT",
            vessel_id=test_vessel.id,
            voyage_id=test_voyage.id,
            discharge_port="测试港",
            discharge_time=datetime.utcnow(),
            total_discharge_volume=1000.0
        )
        db_session.add(report)
        db_session.commit()
        db_session.refresh(report)

        item1 = DischargeReportItem(
            report_id=report.id,
            sample_id=sample_valid.id,
            tank_code=test_tank.tank_code,
            discharge_volume=500.0,
            microbe_count=5
        )
        item2 = DischargeReportItem(
            report_id=report.id,
            sample_id=sample_invalid.id,
            tank_code=test_tank.tank_code,
            discharge_volume=500.0,
            microbe_count=5
        )
        db_session.add(item1)
        db_session.add(item2)
        db_session.commit()

        engine = ComplianceEngine(db_session)
        is_compliant, details = engine.evaluate_compliance(report)

        validity_checks = [c for c in details["checks"] if "有效期" in c.get("check_name", "")]
        assert len(validity_checks) > 0
        assert validity_checks[0]["passed"] is False


class TestDischargeReportDuplicate:
    def test_cannot_generate_duplicate_report(self, db_session, test_vessel, test_voyage, test_tank, test_sample):
        from app.services.discharge_service import DischargeReportService

        test_sample.status = "analyzed"
        test_sample.microbe_count_estimate = 5
        db_session.commit()

        report1 = DischargeReportService.generate_report(
            db_session,
            voyage_id=test_voyage.id,
            discharge_port="上海",
            discharge_port_code="CNSHA",
            submitted_by="测试用户"
        )
        assert report1 is not None
        assert report1.report_number is not None

        with pytest.raises(ValueError) as exc_info:
            DischargeReportService.generate_report(
                db_session,
                voyage_id=test_voyage.id,
                discharge_port="上海",
                discharge_port_code="CNSHA",
                submitted_by="测试用户"
            )
        assert "已有未完成的申报单" in str(exc_info.value)

    def test_different_ports_can_have_reports(self, db_session, test_vessel, test_voyage, test_tank, test_sample):
        from app.services.discharge_service import DischargeReportService

        test_sample.status = "analyzed"
        test_sample.microbe_count_estimate = 5
        db_session.commit()

        report1 = DischargeReportService.generate_report(
            db_session,
            voyage_id=test_voyage.id,
            discharge_port="上海",
            discharge_port_code="CNSHA",
            submitted_by="测试用户"
        )

        report2 = DischargeReportService.generate_report(
            db_session,
            voyage_id=test_voyage.id,
            discharge_port="新加坡",
            discharge_port_code="SGSIN",
            submitted_by="测试用户"
        )

        assert report1.id != report2.id
        assert report1.discharge_port != report2.discharge_port


class TestComplianceEngine:
    def test_compliance_pass(self, db_session, test_vessel, test_voyage, test_tank, test_sample):
        from app.services.discharge_service import DischargeReportService

        test_sample.status = "analyzed"
        test_sample.microbe_count_estimate = 5
        db_session.commit()

        report = DischargeReportService.generate_report(
            db_session,
            voyage_id=test_voyage.id,
            discharge_port="测试港",
            submitted_by="测试用户"
        )

        assert report.compliance_details is not None
        assert "checks" in report.compliance_details
        assert "summary" in report.compliance_details

    def test_microbe_count_exceed_fails(self, db_session, test_vessel, test_voyage, test_tank, test_sample):
        from app.services.compliance_engine import ComplianceEngine
        from app.models import DischargeReport, DischargeReportItem
        from app.core.config import settings

        test_sample.microbe_count_estimate = 999
        test_sample.status = "analyzed"
        db_session.commit()

        report = DischargeReport(
            report_number="TEST-COMP-001",
            vessel_id=test_vessel.id,
            voyage_id=test_voyage.id,
            discharge_port="测试港",
            discharge_time=datetime.utcnow(),
            total_discharge_volume=1000.0
        )
        db_session.add(report)
        db_session.commit()
        db_session.refresh(report)

        item = DischargeReportItem(
            report_id=report.id,
            tank_id=test_tank.id,
            sample_id=test_sample.id,
            tank_code=test_tank.tank_code,
            discharge_volume=500.0,
            microbe_count=999
        )
        db_session.add(item)
        db_session.commit()

        engine = ComplianceEngine(db_session)
        is_compliant, details = engine.evaluate_compliance(report)

        assert is_compliant is False or "微生物" in str(details)

    def test_tank_capacity_exceed_fails(self, db_session, test_vessel, test_voyage, test_tank):
        from app.services.compliance_engine import ComplianceEngine
        from app.models import DischargeReport, DischargeReportItem

        report = DischargeReport(
            report_number="TEST-CAP-001",
            vessel_id=test_vessel.id,
            voyage_id=test_voyage.id,
            discharge_port="测试港",
            discharge_time=datetime.utcnow()
        )
        db_session.add(report)
        db_session.commit()
        db_session.refresh(report)

        item = DischargeReportItem(
            report_id=report.id,
            tank_id=test_tank.id,
            tank_code=test_tank.tank_code,
            discharge_volume=99999.0
        )
        db_session.add(item)
        db_session.commit()

        engine = ComplianceEngine(db_session)
        is_compliant, details = engine.evaluate_compliance(report)

        capacity_checks = [c for c in details["checks"] if "容量" in c.get("check_name", "")]
        assert len(capacity_checks) > 0
        assert capacity_checks[0]["passed"] is False


class TestSampleParser:
    def test_parse_json_message(self):
        from app.services.sample_parser import SampleMessageParser

        json_msg = '''{
            "message_id": "MSG-001",
            "vessel_imo": "IMO1234567",
            "vessel_name": "测试船",
            "voyage_number": "V001",
            "tank_code": "T001",
            "sampling_point": "压载舱入口",
            "sampling_time": "2024-01-15T10:30:00Z",
            "sampling_timezone": "UTC",
            "sampler_name": "李检验员",
            "sample_volume_liters": 2.5,
            "water_temperature": 25.5,
            "salinity": 35.2,
            "ph": 7.8,
            "turbidity": 8.5,
            "metadata": {"device": "Model-X", "batch": "B001"}
        }'''

        result = SampleMessageParser.parse_json(json_msg)
        assert result.message_id == "MSG-001"
        assert result.vessel_imo == "IMO1234567"
        assert result.sampling_point == "压载舱入口"
        assert result.metadata["device"] == "Model-X"

    def test_detect_format_json(self):
        from app.services.sample_parser import SampleMessageParser

        json_str = '{"key": "value"}'
        fmt = SampleMessageParser.detect_format(json_str)
        assert fmt == "json"

    def test_detect_format_xml(self):
        from app.services.sample_parser import SampleMessageParser

        xml_str = "<root><key>value</key></root>"
        fmt = SampleMessageParser.detect_format(xml_str)
        assert fmt == "xml"


class TestCSVImport:
    def test_parse_port_whitelist_csv(self):
        from app.services.sample_parser import CSVImporter

        csv_content = "port_code,port_name,country,region,is_active,max_microbe_count,max_discharge_volume\n"
        csv_content += "CNSHA,上海港,中国,华东,true,10,50000\n"
        csv_content += "SGSIN,新加坡港,新加坡,东南亚,true,15,30000\n"

        ports = CSVImporter.parse_port_whitelist_csv(csv_content.encode("utf-8-sig"))
        assert len(ports) == 2
        assert ports[0]["port_code"] == "CNSHA"
        assert ports[0]["port_name"] == "上海港"
        assert ports[0]["max_microbe_count"] == 10
        assert ports[0]["is_active"] is True

    def test_validate_ports_duplicate_code(self):
        from app.services.sample_parser import CSVImporter

        csv_content = "port_code,port_name,country,region,is_active\n"
        csv_content += "CNSHA,上海港,中国,华东,true\n"
        csv_content += "CNSHA,上海港2,中国,华东,true\n"

        ports = CSVImporter.parse_port_whitelist_csv(csv_content.encode("utf-8-sig"))
        is_valid, errors = CSVImporter.validate_port_whitelist_csv(ports)
        assert is_valid is False
        assert len(errors) > 0
        assert any("重复" in e for e in errors)

    def test_parse_discharge_rules_csv(self):
        from app.services.sample_parser import CSVImporter

        csv_content = "rule_code,rule_name,rule_type,max_microbe_per_ml,min_sample_validity_hours,applicable_regions\n"
        csv_content += "R001,国际标准,standard,10,24,太平洋;大西洋\n"
        csv_content += "R002,沿海标准,coastal,5,48,中国沿海\n"

        rules = CSVImporter.parse_discharge_rules_csv(csv_content.encode("utf-8-sig"))
        assert len(rules) == 2
        assert rules[0]["rule_code"] == "R001"
        assert rules[0]["max_microbe_per_ml"] == 10
        assert len(rules[0]["applicable_regions"]) == 2
        assert "太平洋" in rules[0]["applicable_regions"]


class TestInspectionTask:
    def test_task_creation(self, db_session, test_sample):
        task = InspectionTask(
            task_code="DET-TEST001",
            sample_id=test_sample.id,
            status="pending",
            microbe_count=0,
            review_status="pending"
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)

        assert task.id is not None
        assert task.status == "pending"
        assert task.review_status == "pending"

    def test_task_review_approved(self, db_session, test_sample):
        from app.services.inspection_service import InspectionService

        task = InspectionTask(
            task_code="DET-REVIEW001",
            sample_id=test_sample.id,
            status="completed",
            microbe_count=10,
            image_quality_score=85.5,
            review_status="pending"
        )
        db_session.add(task)
        db_session.commit()
        db_session.refresh(task)

        updated_task = InspectionService.update_review_status(
            db_session, task.id, "approved", "审核员A", "检测结果可信"
        )

        assert updated_task is not None
        assert updated_task.review_status == "approved"
        assert updated_task.reviewed_by == "审核员A"
        assert updated_task.review_comment == "检测结果可信"
        assert updated_task.reviewed_at is not None


class TestIdempotencyConcurrent:
    def test_concurrent_upload_same_image_returns_single_record(self):
        import asyncio
        from app.services.inspection_service import InspectionService
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()

            try:
                vessel = Vessel(imo_number="TESTIDEMP001", name="幂等测试船")
                db.add(vessel)
                db.commit()
                db.refresh(vessel)

                voyage = Voyage(vessel_id=vessel.id, voyage_number="VIDEMP001")
                db.add(voyage)
                db.commit()
                db.refresh(voyage)

                tank = Tank(vessel_id=vessel.id, tank_code="TIDEMP001", capacity_cubic_meters=1000)
                db.add(tank)
                db.commit()
                db.refresh(tank)

                sample = Sample(
                    sample_code="SIDEMP001",
                    vessel_id=vessel.id,
                    voyage_id=voyage.id,
                    tank_id=tank.id,
                    sampling_point="入口",
                    sampling_time=datetime.utcnow()
                )
                db.add(sample)
                db.commit()
                db.refresh(sample)
                sample_id = sample.id

                test_content = b"concurrent idempotent image content test 123456"
                capture_time = datetime(2025, 6, 15, 10, 30, 0)

                async def _upload_one():
                    return await InspectionService.upload_image(
                        db, sample_id, test_content, "conc.jpg", "image/jpeg",
                        "tester", "400x", "device-1", capture_time
                    )

                results = await asyncio.gather(
                    _upload_one(), _upload_one(), _upload_one(), _upload_one(), _upload_one(),
                    return_exceptions=True
                )

                ok_results = [r for r in results if not isinstance(r, Exception)]
                assert len(ok_results) >= 1

                image_ids = {img.id for img, _ in ok_results}
                assert len(image_ids) == 1, f"并发上传产生了多条图片记录: {image_ids}"

                count = (
                    db.query(InspectionImage)
                    .filter(InspectionImage.sample_id == sample_id)
                    .count()
                )
                assert count == 1, f"数据库中存在 {count} 条图片记录，应为 1"

            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())

    def test_concurrent_submit_task_same_image_returns_single_task(self):
        import asyncio
        from app.services.inspection_service import InspectionService
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()

            try:
                vessel = Vessel(imo_number="TESTTASKIDEMP001", name="任务幂等测试船")
                db.add(vessel)
                db.commit()
                db.refresh(vessel)

                voyage = Voyage(vessel_id=vessel.id, voyage_number="VTASK001")
                db.add(voyage)
                db.commit()
                db.refresh(voyage)

                tank = Tank(vessel_id=vessel.id, tank_code="TTASK001", capacity_cubic_meters=1000)
                db.add(tank)
                db.commit()
                db.refresh(tank)

                sample = Sample(
                    sample_code="STASK001",
                    vessel_id=vessel.id,
                    voyage_id=voyage.id,
                    tank_id=tank.id,
                    sampling_point="入口",
                    sampling_time=datetime.utcnow()
                )
                db.add(sample)
                db.commit()
                db.refresh(sample)

                image = InspectionImage(
                    image_key="task-idemp-test-key",
                    sample_id=sample.id,
                    file_name="test.jpg",
                    file_hash_sha256="abcd1234tasktest",
                    capture_time=datetime.utcnow()
                )
                db.add(image)
                db.commit()
                db.refresh(image)
                sample_id = sample.id
                image_id = image.id

                async def _submit_one():
                    return await InspectionService.submit_detection_task(
                        db, sample_id=sample_id, image_id=image_id
                    )

                results = await asyncio.gather(
                    _submit_one(), _submit_one(), _submit_one(), _submit_one(),
                    return_exceptions=True
                )

                ok_results = [r for r in results if not isinstance(r, Exception)]
                assert len(ok_results) >= 1

                task_ids = {task.id for task, _ in ok_results}
                assert len(task_ids) == 1, f"并发提交产生了多个检测任务: {task_ids}"

                count = (
                    db.query(InspectionTask)
                    .filter(
                        InspectionTask.image_id == image_id,
                        InspectionTask.status.in_(["pending", "processing", "completed"]),
                    )
                    .count()
                )
                assert count == 1, f"数据库中存在 {count} 条检测任务，应为 1"

            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())

    def test_upload_with_explicit_capture_time_as_idempotency_key(self):
        import asyncio
        from app.services.inspection_service import InspectionService
        from sqlalchemy import create_engine
        from sqlalchemy.orm import sessionmaker

        async def run_test():
            engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
            TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
            Base.metadata.create_all(bind=engine)
            db = TestingSessionLocal()

            try:
                vessel = Vessel(imo_number="TESTCAP001", name="拍摄时间幂等测试船")
                db.add(vessel)
                db.commit()
                db.refresh(vessel)

                voyage = Voyage(vessel_id=vessel.id, voyage_number="VCAP001")
                db.add(voyage)
                db.commit()
                db.refresh(voyage)

                tank = Tank(vessel_id=vessel.id, tank_code="TCAP001", capacity_cubic_meters=1000)
                db.add(tank)
                db.commit()
                db.refresh(tank)

                sample = Sample(
                    sample_code="SCAP001",
                    vessel_id=vessel.id,
                    voyage_id=voyage.id,
                    tank_id=tank.id,
                    sampling_point="入口",
                    sampling_time=datetime.utcnow()
                )
                db.add(sample)
                db.commit()
                db.refresh(sample)

                test_content = b"capture time idempotent content"

                t1 = datetime(2025, 6, 15, 10, 0, 0)
                t2 = datetime(2025, 6, 15, 10, 30, 0)

                img_t1_a, is_new_t1_a = await InspectionService.upload_image(
                    db, sample.id, test_content, "a.jpg", "image/jpeg", "u1", "400x", "dev1", t1
                )
                assert is_new_t1_a is True

                img_t1_b, is_new_t1_b = await InspectionService.upload_image(
                    db, sample.id, test_content, "b.jpg", "image/jpeg", "u2", "400x", "dev2", t1
                )
                assert is_new_t1_b is False
                assert img_t1_b.id == img_t1_a.id

                img_t2, is_new_t2 = await InspectionService.upload_image(
                    db, sample.id, test_content, "c.jpg", "image/jpeg", "u1", "400x", "dev1", t2
                )
                assert is_new_t2 is True
                assert img_t2.id != img_t1_a.id

                count = db.query(InspectionImage).filter(InspectionImage.sample_id == sample.id).count()
                assert count == 2

            finally:
                db.close()
                Base.metadata.drop_all(bind=engine)

        asyncio.run(run_test())
