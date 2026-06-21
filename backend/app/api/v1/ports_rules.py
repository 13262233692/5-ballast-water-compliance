from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from typing import Optional, List
from app.core.database import get_db
from app import schemas
from app.services.port_rule_service import PortWhitelistService, DischargeRuleService

router = APIRouter()


@router.get("/ports", response_model=List[schemas.PortWhitelist])
def list_ports(
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    country: Optional[str] = None,
    region: Optional[str] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return PortWhitelistService.list_ports(
        db, skip=skip, limit=limit,
        is_active=is_active, country=country,
        region=region, keyword=keyword
    )


@router.get("/ports/{port_id}", response_model=schemas.PortWhitelist)
def get_port(port_id: int, db: Session = Depends(get_db)):
    port = PortWhitelistService.get_port(db, port_id)
    if not port:
        raise HTTPException(status_code=404, detail="Port not found")
    return port


@router.get("/ports/code/{port_code}", response_model=schemas.PortWhitelist)
def get_port_by_code(port_code: str, db: Session = Depends(get_db)):
    port = PortWhitelistService.get_port_by_code(db, port_code)
    if not port:
        raise HTTPException(status_code=404, detail="Port not found")
    return port


@router.post("/ports", response_model=schemas.PortWhitelist)
def create_port(port_in: schemas.PortWhitelistCreate, db: Session = Depends(get_db)):
    existing = PortWhitelistService.get_port_by_code(db, port_in.port_code)
    if existing:
        raise HTTPException(status_code=400, detail="Port with this code already exists")
    return PortWhitelistService.create_port(db, port_in)


@router.put("/ports/{port_id}", response_model=schemas.PortWhitelist)
def update_port(port_id: int, port_in: schemas.PortWhitelistUpdate, db: Session = Depends(get_db)):
    port = PortWhitelistService.update_port(db, port_id, port_in)
    if not port:
        raise HTTPException(status_code=404, detail="Port not found")
    return port


@router.delete("/ports/{port_id}")
def delete_port(port_id: int, db: Session = Depends(get_db)):
    success = PortWhitelistService.delete_port(db, port_id)
    if not success:
        raise HTTPException(status_code=404, detail="Port not found")
    return {"message": "Port deleted successfully"}


@router.post("/ports/import/csv")
async def import_ports_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be CSV format")

    content = await file.read()
    result = PortWhitelistService.import_from_csv(db, content)

    if not result["success"]:
        raise HTTPException(status_code=400, detail={
            "message": "CSV validation failed",
            "errors": result["errors"]
        })

    return result


@router.get("/rules", response_model=List[schemas.DischargeRule])
def list_rules(
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    rule_type: Optional[str] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return DischargeRuleService.list_rules(
        db, skip=skip, limit=limit,
        is_active=is_active, rule_type=rule_type,
        keyword=keyword
    )


@router.get("/rules/{rule_id}", response_model=schemas.DischargeRule)
def get_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = DischargeRuleService.get_rule(db, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.get("/rules/code/{rule_code}", response_model=schemas.DischargeRule)
def get_rule_by_code(rule_code: str, db: Session = Depends(get_db)):
    rule = DischargeRuleService.get_rule_by_code(db, rule_code)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.post("/rules", response_model=schemas.DischargeRule)
def create_rule(rule_in: schemas.DischargeRuleCreate, db: Session = Depends(get_db)):
    existing = DischargeRuleService.get_rule_by_code(db, rule_in.rule_code)
    if existing:
        raise HTTPException(status_code=400, detail="Rule with this code already exists")
    return DischargeRuleService.create_rule(db, rule_in)


@router.put("/rules/{rule_id}", response_model=schemas.DischargeRule)
def update_rule(rule_id: int, rule_in: schemas.DischargeRuleUpdate, db: Session = Depends(get_db)):
    rule = DischargeRuleService.update_rule(db, rule_id, rule_in)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found")
    return rule


@router.delete("/rules/{rule_id}")
def delete_rule(rule_id: int, db: Session = Depends(get_db)):
    success = DischargeRuleService.delete_rule(db, rule_id)
    if not success:
        raise HTTPException(status_code=404, detail="Rule not found")
    return {"message": "Rule deleted successfully"}


@router.post("/rules/import/csv")
async def import_rules_csv(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename or not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="File must be CSV format")

    content = await file.read()
    result = DischargeRuleService.import_from_csv(db, content)

    if not result["success"]:
        raise HTTPException(status_code=400, detail={
            "message": "CSV validation failed",
            "errors": result["errors"]
        })

    return result
