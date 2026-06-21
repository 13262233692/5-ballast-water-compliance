from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional
from sqlalchemy.orm import Session
from app.models import DischargeReport, Sample, Tank, PortWhitelist, DischargeRule, Voyage
from app.core.config import settings


class ComplianceEngine:
    def __init__(self, db: Session):
        self.db = db

    def evaluate_compliance(self, report: DischargeReport) -> Tuple[bool, Dict[str, Any]]:
        details = {
            "checks": [],
            "warnings": [],
            "summary": {}
        }

        is_compliant = True

        check_pass, check_detail = self._check_port_whitelist(report)
        details["checks"].append(check_detail)
        if not check_pass:
            is_compliant = False

        check_pass, check_detail = self._check_sample_validity(report)
        details["checks"].append(check_detail)
        if not check_pass:
            is_compliant = False

        check_pass, check_detail = self._check_microbe_counts(report)
        details["checks"].append(check_detail)
        if not check_pass:
            is_compliant = False

        check_pass, check_detail = self._check_tank_capacity(report)
        details["checks"].append(check_detail)
        if not check_pass:
            is_compliant = False

        check_pass, check_detail = self._check_discharge_rules(report)
        details["checks"].append(check_detail)
        if not check_pass:
            is_compliant = False

        total_checks = len(details["checks"])
        passed_checks = sum(1 for c in details["checks"] if c.get("passed"))
        details["summary"] = {
            "total_checks": total_checks,
            "passed_checks": passed_checks,
            "failed_checks": total_checks - passed_checks,
            "overall_compliant": is_compliant
        }

        return is_compliant, details

    def _check_port_whitelist(self, report: DischargeReport) -> Tuple[bool, Dict[str, Any]]:
        port = self.db.query(PortWhitelist).filter(
            PortWhitelist.port_code == report.discharge_port_code
        ).first()

        if not port:
            port = self.db.query(PortWhitelist).filter(
                PortWhitelist.port_name == report.discharge_port
            ).first()

        if not port:
            return True, {
                "check_name": "港口白名单检查",
                "passed": True,
                "status": "warning",
                "message": "港口不在白名单中，使用默认规则",
                "port_code": report.discharge_port_code,
                "port_name": report.discharge_port
            }

        if not port.is_active:
            return False, {
                "check_name": "港口白名单检查",
                "passed": False,
                "status": "failed",
                "message": "港口已停用，不允许排放",
                "port_code": port.port_code,
                "port_name": port.port_name
            }

        return True, {
            "check_name": "港口白名单检查",
            "passed": True,
            "status": "passed",
            "message": "港口在白名单中，允许排放",
            "port_code": port.port_code,
            "port_name": port.port_name,
            "max_microbe_count": port.max_microbe_count,
            "max_discharge_volume": port.max_discharge_volume
        }

    def _check_sample_validity(self, report: DischargeReport) -> Tuple[bool, Dict[str, Any]]:
        if not report.discharge_time:
            return True, {
                "check_name": "采样有效期检查",
                "passed": True,
                "status": "warning",
                "message": "排放时间未设置，跳过有效期检查"
            }

        sample_ids = [item.sample_id for item in report.report_items if item.sample_id]
        if not sample_ids:
            return False, {
                "check_name": "采样有效期检查",
                "passed": False,
                "status": "failed",
                "message": "申报单没有关联采样记录"
            }

        samples = self.db.query(Sample).filter(Sample.id.in_(sample_ids)).all()
        if not samples:
            return False, {
                "check_name": "采样有效期检查",
                "passed": False,
                "status": "failed",
                "message": "未找到关联的采样记录"
            }

        validity_hours = settings.SAMPLE_VALIDITY_HOURS
        invalid_samples = []

        for sample in samples:
            if sample.sampling_time and report.discharge_time:
                time_diff = report.discharge_time - sample.sampling_time
                hours_diff = time_diff.total_seconds() / 3600
                if hours_diff > validity_hours:
                    invalid_samples.append({
                        "sample_code": sample.sample_code,
                        "sampling_time": sample.sampling_time.isoformat(),
                        "hours_elapsed": round(hours_diff, 2),
                        "max_validity_hours": validity_hours
                    })

        if invalid_samples:
            return False, {
                "check_name": "采样有效期检查",
                "passed": False,
                "status": "failed",
                "message": f"{len(invalid_samples)} 个采样样本已超过有效期",
                "max_validity_hours": validity_hours,
                "invalid_samples": invalid_samples
            }

        return True, {
            "check_name": "采样有效期检查",
            "passed": True,
            "status": "passed",
            "message": "所有采样样本均在有效期内",
            "max_validity_hours": validity_hours,
            "sample_count": len(samples)
        }

    def _check_microbe_counts(self, report: DischargeReport) -> Tuple[bool, Dict[str, Any]]:
        port = self.db.query(PortWhitelist).filter(
            (PortWhitelist.port_code == report.discharge_port_code) |
            (PortWhitelist.port_name == report.discharge_port)
        ).first()

        max_microbe = port.max_microbe_count if port and port.max_microbe_count else settings.MICROBE_DETECTION_THRESHOLD

        failed_items = []
        for item in report.report_items:
            if item.microbe_count is not None and item.microbe_count > max_microbe:
                failed_items.append({
                    "tank_code": item.tank_code,
                    "microbe_count": item.microbe_count,
                    "max_allowed": max_microbe,
                    "exceed_by": item.microbe_count - max_microbe
                })

        if failed_items:
            return False, {
                "check_name": "微生物数量检查",
                "passed": False,
                "status": "failed",
                "message": f"{len(failed_items)} 个压载舱微生物数量超标",
                "max_allowed": max_microbe,
                "failed_items": failed_items
            }

        return True, {
            "check_name": "微生物数量检查",
            "passed": True,
            "status": "passed",
            "message": "所有压载舱微生物数量符合标准",
            "max_allowed": max_microbe,
            "item_count": len(report.report_items)
        }

    def _check_tank_capacity(self, report: DischargeReport) -> Tuple[bool, Dict[str, Any]]:
        if not report.report_items:
            return True, {
                "check_name": "压载舱容量检查",
                "passed": True,
                "status": "warning",
                "message": "没有排放明细项，跳过容量检查"
            }

        warnings = []
        for item in report.report_items:
            if item.tank_id:
                tank = self.db.query(Tank).filter(Tank.id == item.tank_id).first()
                if tank and item.discharge_volume and item.discharge_volume > tank.capacity_cubic_meters:
                    warnings.append({
                        "tank_code": item.tank_code or tank.tank_code,
                        "discharge_volume": item.discharge_volume,
                        "tank_capacity": tank.capacity_cubic_meters,
                        "exceed_by": item.discharge_volume - tank.capacity_cubic_meters
                    })

        if warnings:
            return False, {
                "check_name": "压载舱容量检查",
                "passed": False,
                "status": "failed",
                "message": f"{len(warnings)} 个压载舱排放量超过舱容量",
                "warnings": warnings
            }

        return True, {
            "check_name": "压载舱容量检查",
            "passed": True,
            "status": "passed",
            "message": "所有排放量在压载舱容量范围内",
            "item_count": len(report.report_items)
        }

    def _check_discharge_rules(self, report: DischargeReport) -> Tuple[bool, Dict[str, Any]]:
        active_rules = self.db.query(DischargeRule).filter(
            DischargeRule.is_active == True
        ).order_by(DischargeRule.priority.desc()).all()

        if not active_rules:
            return True, {
                "check_name": "排放规则检查",
                "passed": True,
                "status": "warning",
                "message": "没有配置排放规则，跳过检查"
            }

        applicable_rules = []
        for rule in active_rules:
            if not rule.applicable_regions:
                applicable_rules.append(rule)
                continue
            voyage = self.db.query(Voyage).filter(Voyage.id == report.voyage_id).first()
            if voyage and voyage.departure_port:
                for region in rule.applicable_regions:
                    if region.lower() in voyage.departure_port.lower() or region.lower() in report.discharge_port.lower():
                        applicable_rules.append(rule)
                        break

        failed_rules = []
        for rule in applicable_rules:
            if rule.max_microbe_per_ml is not None:
                for item in report.report_items:
                    if item.microbe_count is not None and item.discharge_volume:
                        density = item.microbe_count / item.discharge_volume if item.discharge_volume > 0 else 0
                        if density > rule.max_microbe_per_ml:
                            failed_rules.append({
                                "rule_code": rule.rule_code,
                                "rule_name": rule.rule_name,
                                "reason": f"微生物密度 {density:.2f} /ml 超过限制 {rule.max_microbe_per_ml} /ml",
                                "tank_code": item.tank_code
                            })

        if failed_rules:
            return False, {
                "check_name": "排放规则检查",
                "passed": False,
                "status": "failed",
                "message": f"{len(failed_rules)} 条排放规则未通过",
                "applicable_rules_count": len(applicable_rules),
                "failed_rules": failed_rules
            }

        return True, {
            "check_name": "排放规则检查",
            "passed": True,
            "status": "passed",
            "message": f"通过 {len(applicable_rules)} 条排放规则检查",
            "applicable_rules_count": len(applicable_rules),
            "rules": [{"code": r.rule_code, "name": r.rule_name} for r in applicable_rules]
        }
