from typing import List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_
from app.models import (
    DischargeReport, DischargeReportItem, Sample, Tank, Voyage, Vessel,
    PortWhitelist, DischargeRule, InspectionTask
)
from app import schemas
from app.services.compliance_engine import ComplianceEngine
import uuid


def _compute_sample_microbe_count(db: Session, sample: Sample) -> int:
    if sample.microbe_count_estimate is not None:
        return sample.microbe_count_estimate

    completed_tasks = (
        db.query(InspectionTask)
        .filter(
            InspectionTask.sample_id == sample.id,
            InspectionTask.status == "completed",
            InspectionTask.microbe_count.isnot(None),
        )
        .all()
    )
    if not completed_tasks:
        return 0

    by_image = {}
    for t in completed_tasks:
        key = t.image_id or "sample-level"
        if key not in by_image or (t.completed_at and t.completed_at > by_image[key].completed_at):
            by_image[key] = t

    counts = [t.microbe_count for t in by_image.values()]
    if not counts:
        return 0
    return max(counts)


class DischargeReportService:
    @staticmethod
    def get_report(db: Session, report_id: int) -> Optional[DischargeReport]:
        return db.query(DischargeReport).filter(DischargeReport.id == report_id).first()

    @staticmethod
    def get_report_by_number(db: Session, report_number: str) -> Optional[DischargeReport]:
        return db.query(DischargeReport).filter(DischargeReport.report_number == report_number).first()

    @staticmethod
    def list_reports(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        vessel_id: Optional[int] = None,
        voyage_id: Optional[int] = None,
        status: Optional[str] = None,
        discharge_port: Optional[str] = None,
        compliance_result: Optional[bool] = None,
        keyword: Optional[str] = None
    ) -> List[DischargeReport]:
        query = db.query(DischargeReport)
        if vessel_id:
            query = query.filter(DischargeReport.vessel_id == vessel_id)
        if voyage_id:
            query = query.filter(DischargeReport.voyage_id == voyage_id)
        if status:
            query = query.filter(DischargeReport.status == status)
        if discharge_port:
            query = query.filter(DischargeReport.discharge_port.contains(discharge_port))
        if compliance_result is not None:
            query = query.filter(DischargeReport.compliance_result == compliance_result)
        if keyword:
            query = query.filter(or_(
                DischargeReport.report_number.contains(keyword),
                DischargeReport.discharge_port.contains(keyword)
            ))
        return query.order_by(desc(DischargeReport.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_reports(
        db: Session,
        vessel_id: Optional[int] = None,
        voyage_id: Optional[int] = None,
        status: Optional[str] = None,
        discharge_port: Optional[str] = None,
        compliance_result: Optional[bool] = None,
        keyword: Optional[str] = None
    ) -> int:
        query = db.query(DischargeReport)
        if vessel_id:
            query = query.filter(DischargeReport.vessel_id == vessel_id)
        if voyage_id:
            query = query.filter(DischargeReport.voyage_id == voyage_id)
        if status:
            query = query.filter(DischargeReport.status == status)
        if discharge_port:
            query = query.filter(DischargeReport.discharge_port.contains(discharge_port))
        if compliance_result is not None:
            query = query.filter(DischargeReport.compliance_result == compliance_result)
        if keyword:
            query = query.filter(or_(
                DischargeReport.report_number.contains(keyword),
                DischargeReport.discharge_port.contains(keyword)
            ))
        return query.count()

    @staticmethod
    def create_report(db: Session, report_in: schemas.DischargeReportCreate) -> DischargeReport:
        report_data = report_in.model_dump()
        report_items_data = report_data.pop("report_items", [])

        report = DischargeReport(**report_data)
        db.add(report)
        db.flush()

        total_volume = 0.0
        for item_data in report_items_data:
            item = DischargeReportItem(report_id=report.id, **item_data)
            db.add(item)
            if item.discharge_volume:
                total_volume += item.discharge_volume

        if not report.total_discharge_volume and total_volume > 0:
            report.total_discharge_volume = total_volume

        db.commit()
        db.refresh(report)
        return report

    @staticmethod
    def generate_report(
        db: Session,
        voyage_id: int,
        discharge_port: str,
        discharge_port_code: Optional[str] = None,
        discharge_time: Optional[datetime] = None,
        submitted_by: Optional[str] = None
    ) -> DischargeReport:
        voyage = db.query(Voyage).filter(Voyage.id == voyage_id).first()
        if not voyage:
            raise ValueError("Voyage not found")

        existing_report = db.query(DischargeReport).filter(
            DischargeReport.voyage_id == voyage_id,
            DischargeReport.discharge_port == discharge_port,
            DischargeReport.status.in_(["draft", "submitted", "under_review"])
        ).first()

        if existing_report:
            raise ValueError(f"该航次在 {discharge_port} 港已有未完成的申报单: {existing_report.report_number}")

        report_number = f"DR-{uuid.uuid4().hex[:10].upper()}"

        samples = db.query(Sample).filter(
            Sample.voyage_id == voyage_id,
            Sample.status.in_(["analyzed", "reviewed"])
        ).all()

        report_items = []
        total_volume = 0.0

        for sample in samples:
            tank = db.query(Tank).filter(Tank.id == sample.tank_id).first()
            discharge_volume = tank.capacity_cubic_meters if tank else 0.0
            microbe_count = _compute_sample_microbe_count(db, sample)

            item_data = {
                "tank_id": sample.tank_id,
                "sample_id": sample.id,
                "tank_code": tank.tank_code if tank else "",
                "discharge_volume": discharge_volume,
                "microbe_count": microbe_count
            }
            report_items.append(item_data)
            total_volume += discharge_volume

        report_in = schemas.DischargeReportCreate(
            report_number=report_number,
            vessel_id=voyage.vessel_id,
            voyage_id=voyage_id,
            discharge_port=discharge_port,
            discharge_port_code=discharge_port_code,
            discharge_time=discharge_time or datetime.utcnow(),
            total_discharge_volume=total_volume,
            status="draft",
            submitted_by=submitted_by,
            report_items=[schemas.DischargeReportItemCreate(**item) for item in report_items]
        )

        report = DischargeReportService.create_report(db, report_in)

        engine = ComplianceEngine(db)
        is_compliant, details = engine.evaluate_compliance(report)
        report.compliance_result = is_compliant
        report.compliance_details = details

        for item in report.report_items:
            sample = db.query(Sample).filter(Sample.id == item.sample_id).first()
            if sample and sample.microbe_count_estimate is not None:
                port = db.query(PortWhitelist).filter(
                    (PortWhitelist.port_code == report.discharge_port_code) |
                    (PortWhitelist.port_name == report.discharge_port)
                ).first()
                from app.core.config import settings
                max_microbe = port.max_microbe_count if port and port.max_microbe_count else settings.MICROBE_DETECTION_THRESHOLD
                item.is_compliant = sample.microbe_count_estimate <= max_microbe

        db.commit()
        db.refresh(report)

        return report

    @staticmethod
    def submit_report(db: Session, report_id: int, submitted_by: str) -> Optional[DischargeReport]:
        report = DischargeReportService.get_report(db, report_id)
        if not report or report.status != "draft":
            return None

        report.status = "submitted"
        report.submitted_by = submitted_by
        report.submitted_at = datetime.utcnow()

        db.commit()
        db.refresh(report)
        return report

    @staticmethod
    def approve_report(db: Session, report_id: int, approved_by: str) -> Optional[DischargeReport]:
        report = DischargeReportService.get_report(db, report_id)
        if not report or report.status != "submitted":
            return None

        report.status = "approved"
        report.approved_by = approved_by
        report.approved_at = datetime.utcnow()

        db.commit()
        db.refresh(report)
        return report

    @staticmethod
    def reject_report(db: Session, report_id: int, approved_by: str, remark: Optional[str] = None) -> Optional[DischargeReport]:
        report = DischargeReportService.get_report(db, report_id)
        if not report or report.status != "submitted":
            return None

        report.status = "rejected"
        report.approved_by = approved_by
        report.approved_at = datetime.utcnow()
        if remark:
            report.remark = remark

        db.commit()
        db.refresh(report)
        return report

    @staticmethod
    def evaluate_compliance(db: Session, report_id: int) -> Tuple[bool, dict]:
        report = DischargeReportService.get_report(db, report_id)
        if not report:
            raise ValueError("Report not found")

        engine = ComplianceEngine(db)
        is_compliant, details = engine.evaluate_compliance(report)

        report.compliance_result = is_compliant
        report.compliance_details = details
        db.commit()

        return is_compliant, details

    @staticmethod
    def update_report(db: Session, report_id: int, report_in: schemas.DischargeReportUpdate) -> Optional[DischargeReport]:
        report = DischargeReportService.get_report(db, report_id)
        if not report:
            return None
        update_data = report_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(report, key, value)
        db.commit()
        db.refresh(report)
        return report

    @staticmethod
    def delete_report(db: Session, report_id: int) -> bool:
        report = DischargeReportService.get_report(db, report_id)
        if not report:
            return False
        db.delete(report)
        db.commit()
        return True
