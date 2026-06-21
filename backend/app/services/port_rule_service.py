from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.models import PortWhitelist, DischargeRule
from app import schemas
from app.services.sample_parser import CSVImporter


class PortWhitelistService:
    @staticmethod
    def get_port(db: Session, port_id: int) -> Optional[PortWhitelist]:
        return db.query(PortWhitelist).filter(PortWhitelist.id == port_id).first()

    @staticmethod
    def get_port_by_code(db: Session, port_code: str) -> Optional[PortWhitelist]:
        return db.query(PortWhitelist).filter(PortWhitelist.port_code == port_code).first()

    @staticmethod
    def list_ports(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        country: Optional[str] = None,
        region: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> List[PortWhitelist]:
        query = db.query(PortWhitelist)
        if is_active is not None:
            query = query.filter(PortWhitelist.is_active == is_active)
        if country:
            query = query.filter(PortWhitelist.country.contains(country))
        if region:
            query = query.filter(PortWhitelist.region.contains(region))
        if keyword:
            query = query.filter(
                (PortWhitelist.port_code.contains(keyword)) |
                (PortWhitelist.port_name.contains(keyword))
            )
        return query.order_by(desc(PortWhitelist.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_ports(
        db: Session,
        is_active: Optional[bool] = None,
        country: Optional[str] = None,
        region: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> int:
        query = db.query(PortWhitelist)
        if is_active is not None:
            query = query.filter(PortWhitelist.is_active == is_active)
        if country:
            query = query.filter(PortWhitelist.country.contains(country))
        if region:
            query = query.filter(PortWhitelist.region.contains(region))
        if keyword:
            query = query.filter(
                (PortWhitelist.port_code.contains(keyword)) |
                (PortWhitelist.port_name.contains(keyword))
            )
        return query.count()

    @staticmethod
    def create_port(db: Session, port_in: schemas.PortWhitelistCreate) -> PortWhitelist:
        port = PortWhitelist(**port_in.model_dump())
        db.add(port)
        db.commit()
        db.refresh(port)
        return port

    @staticmethod
    def update_port(db: Session, port_id: int, port_in: schemas.PortWhitelistUpdate) -> Optional[PortWhitelist]:
        port = PortWhitelistService.get_port(db, port_id)
        if not port:
            return None
        update_data = port_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(port, key, value)
        db.commit()
        db.refresh(port)
        return port

    @staticmethod
    def delete_port(db: Session, port_id: int) -> bool:
        port = PortWhitelistService.get_port(db, port_id)
        if not port:
            return False
        db.delete(port)
        db.commit()
        return True

    @staticmethod
    def import_from_csv(db: Session, file_content: bytes) -> dict:
        ports_data = CSVImporter.parse_port_whitelist_csv(file_content)
        is_valid, errors = CSVImporter.validate_port_whitelist_csv(ports_data)

        if not is_valid:
            return {
                "success": False,
                "imported_count": 0,
                "updated_count": 0,
                "errors": errors
            }

        imported = 0
        updated = 0

        for port_data in ports_data:
            existing = PortWhitelistService.get_port_by_code(db, port_data["port_code"])
            if existing:
                for key, value in port_data.items():
                    if value is not None and hasattr(existing, key):
                        setattr(existing, key, value)
                updated += 1
            else:
                port_in = schemas.PortWhitelistCreate(**port_data)
                port = PortWhitelist(**port_in.model_dump())
                db.add(port)
                imported += 1

        db.commit()

        return {
            "success": True,
            "imported_count": imported,
            "updated_count": updated,
            "total_count": len(ports_data),
            "errors": []
        }


class DischargeRuleService:
    @staticmethod
    def get_rule(db: Session, rule_id: int) -> Optional[DischargeRule]:
        return db.query(DischargeRule).filter(DischargeRule.id == rule_id).first()

    @staticmethod
    def get_rule_by_code(db: Session, rule_code: str) -> Optional[DischargeRule]:
        return db.query(DischargeRule).filter(DischargeRule.rule_code == rule_code).first()

    @staticmethod
    def list_rules(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        is_active: Optional[bool] = None,
        rule_type: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> List[DischargeRule]:
        query = db.query(DischargeRule)
        if is_active is not None:
            query = query.filter(DischargeRule.is_active == is_active)
        if rule_type:
            query = query.filter(DischargeRule.rule_type == rule_type)
        if keyword:
            query = query.filter(
                (DischargeRule.rule_code.contains(keyword)) |
                (DischargeRule.rule_name.contains(keyword))
            )
        return query.order_by(desc(DischargeRule.priority), desc(DischargeRule.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_rules(
        db: Session,
        is_active: Optional[bool] = None,
        rule_type: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> int:
        query = db.query(DischargeRule)
        if is_active is not None:
            query = query.filter(DischargeRule.is_active == is_active)
        if rule_type:
            query = query.filter(DischargeRule.rule_type == rule_type)
        if keyword:
            query = query.filter(
                (DischargeRule.rule_code.contains(keyword)) |
                (DischargeRule.rule_name.contains(keyword))
            )
        return query.count()

    @staticmethod
    def create_rule(db: Session, rule_in: schemas.DischargeRuleCreate) -> DischargeRule:
        rule = DischargeRule(**rule_in.model_dump())
        db.add(rule)
        db.commit()
        db.refresh(rule)
        return rule

    @staticmethod
    def update_rule(db: Session, rule_id: int, rule_in: schemas.DischargeRuleUpdate) -> Optional[DischargeRule]:
        rule = DischargeRuleService.get_rule(db, rule_id)
        if not rule:
            return None
        update_data = rule_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(rule, key, value)
        db.commit()
        db.refresh(rule)
        return rule

    @staticmethod
    def delete_rule(db: Session, rule_id: int) -> bool:
        rule = DischargeRuleService.get_rule(db, rule_id)
        if not rule:
            return False
        db.delete(rule)
        db.commit()
        return True

    @staticmethod
    def import_from_csv(db: Session, file_content: bytes) -> dict:
        rules_data = CSVImporter.parse_discharge_rules_csv(file_content)
        is_valid, errors = CSVImporter.validate_discharge_rules_csv(rules_data)

        if not is_valid:
            return {
                "success": False,
                "imported_count": 0,
                "updated_count": 0,
                "errors": errors
            }

        imported = 0
        updated = 0

        for rule_data in rules_data:
            existing = DischargeRuleService.get_rule_by_code(db, rule_data["rule_code"])
            if existing:
                for key, value in rule_data.items():
                    if value is not None and hasattr(existing, key):
                        setattr(existing, key, value)
                updated += 1
            else:
                rule_in = schemas.DischargeRuleCreate(**rule_data)
                rule = DischargeRule(**rule_in.model_dump())
                db.add(rule)
                imported += 1

        db.commit()

        return {
            "success": True,
            "imported_count": imported,
            "updated_count": updated,
            "total_count": len(rules_data),
            "errors": []
        }
