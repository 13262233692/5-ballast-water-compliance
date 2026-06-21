from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from datetime import datetime
from app.core.database import get_db
from app import schemas
from app.services.discharge_service import DischargeReportService

router = APIRouter()


@router.get("/reports", response_model=List[schemas.DischargeReport])
def list_reports(
    skip: int = 0,
    limit: int = 100,
    vessel_id: Optional[int] = None,
    voyage_id: Optional[int] = None,
    status: Optional[str] = None,
    discharge_port: Optional[str] = None,
    compliance_result: Optional[bool] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return DischargeReportService.list_reports(
        db, skip=skip, limit=limit,
        vessel_id=vessel_id, voyage_id=voyage_id,
        status=status, discharge_port=discharge_port,
        compliance_result=compliance_result, keyword=keyword
    )


@router.get("/reports/{report_id}", response_model=schemas.DischargeReport)
def get_report(report_id: int, db: Session = Depends(get_db)):
    report = DischargeReportService.get_report(db, report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.get("/reports/number/{report_number}", response_model=schemas.DischargeReport)
def get_report_by_number(report_number: str, db: Session = Depends(get_db)):
    report = DischargeReportService.get_report_by_number(db, report_number)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.post("/reports", response_model=schemas.DischargeReport)
def create_report(report_in: schemas.DischargeReportCreate, db: Session = Depends(get_db)):
    existing = DischargeReportService.get_report_by_number(db, report_in.report_number)
    if existing:
        raise HTTPException(status_code=400, detail="Report with this number already exists")
    return DischargeReportService.create_report(db, report_in)


@router.post("/reports/generate", response_model=schemas.DischargeReport)
def generate_report(
    voyage_id: int,
    discharge_port: str,
    discharge_port_code: Optional[str] = None,
    discharge_time: Optional[datetime] = None,
    submitted_by: Optional[str] = None,
    db: Session = Depends(get_db)
):
    try:
        return DischargeReportService.generate_report(
            db, voyage_id=voyage_id,
            discharge_port=discharge_port,
            discharge_port_code=discharge_port_code,
            discharge_time=discharge_time,
            submitted_by=submitted_by
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/reports/{report_id}/submit", response_model=schemas.DischargeReport)
def submit_report(report_id: int, submitted_by: str, db: Session = Depends(get_db)):
    report = DischargeReportService.submit_report(db, report_id, submitted_by)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found or not in draft status")
    return report


@router.post("/reports/{report_id}/approve", response_model=schemas.DischargeReport)
def approve_report(report_id: int, approved_by: str, db: Session = Depends(get_db)):
    report = DischargeReportService.approve_report(db, report_id, approved_by)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found or not in submitted status")
    return report


@router.post("/reports/{report_id}/reject", response_model=schemas.DischargeReport)
def reject_report(
    report_id: int,
    approved_by: str,
    remark: Optional[str] = None,
    db: Session = Depends(get_db)
):
    report = DischargeReportService.reject_report(db, report_id, approved_by, remark)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found or not in submitted status")
    return report


@router.post("/reports/{report_id}/evaluate")
def evaluate_compliance(report_id: int, db: Session = Depends(get_db)):
    try:
        is_compliant, details = DischargeReportService.evaluate_compliance(db, report_id)
        return {
            "compliant": is_compliant,
            "details": details
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.put("/reports/{report_id}", response_model=schemas.DischargeReport)
def update_report(report_id: int, report_in: schemas.DischargeReportUpdate, db: Session = Depends(get_db)):
    report = DischargeReportService.update_report(db, report_id, report_in)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.delete("/reports/{report_id}")
def delete_report(report_id: int, db: Session = Depends(get_db)):
    success = DischargeReportService.delete_report(db, report_id)
    if not success:
        raise HTTPException(status_code=404, detail="Report not found")
    return {"message": "Report deleted successfully"}
