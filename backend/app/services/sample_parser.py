import csv
import io
import json
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional
from pydantic import BaseModel


class BallastWaterSampleMessage(BaseModel):
    message_id: str
    vessel_imo: str
    vessel_name: str
    voyage_number: str
    tank_code: str
    sampling_point: str
    sampling_time: str
    sampling_timezone: str
    sampler_name: str
    sample_volume_liters: float
    water_temperature: float
    salinity: float
    ph: float
    turbidity: float
    metadata: Dict[str, Any] = {}


class SampleMessageParser:
    @staticmethod
    def parse_json(message_str: str) -> BallastWaterSampleMessage:
        data = json.loads(message_str)
        return BallastWaterSampleMessage(**data)

    @staticmethod
    def parse_xml(message_str: str) -> BallastWaterSampleMessage:
        import xml.etree.ElementTree as ET
        root = ET.fromstring(message_str)
        data = {}
        for child in root:
            if child.tag == "metadata":
                metadata = {}
                for meta_child in child:
                    metadata[meta_child.tag] = meta_child.text
                data["metadata"] = metadata
            else:
                data[child.tag] = child.text
        return BallastWaterSampleMessage(**data)

    @staticmethod
    def parse_csv_line(csv_line: str) -> BallastWaterSampleMessage:
        reader = csv.DictReader(io.StringIO(csv_line))
        row = next(reader)
        return BallastWaterSampleMessage(**row)

    @staticmethod
    def detect_format(message_str: str) -> str:
        stripped = message_str.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            return "json"
        elif stripped.startswith("<"):
            return "xml"
        else:
            return "csv"

    @classmethod
    def parse_auto(cls, message_str: str) -> BallastWaterSampleMessage:
        fmt = cls.detect_format(message_str)
        if fmt == "json":
            return cls.parse_json(message_str)
        elif fmt == "xml":
            return cls.parse_xml(message_str)
        else:
            return cls.parse_csv_line(message_str)


class CSVImporter:
    @staticmethod
    def parse_port_whitelist_csv(file_content: bytes) -> List[Dict[str, Any]]:
        content = file_content.decode('utf-8-sig')
        reader = csv.DictReader(io.StringIO(content))
        ports = []
        for row in reader:
            port = {
                "port_code": row.get("port_code", "").strip(),
                "port_name": row.get("port_name", "").strip(),
                "country": row.get("country", "").strip(),
                "region": row.get("region", "").strip(),
                "is_active": row.get("is_active", "true").strip().lower() in ("true", "1", "yes"),
                "max_microbe_count": int(row["max_microbe_count"]) if row.get("max_microbe_count") else None,
                "max_discharge_volume": float(row["max_discharge_volume"]) if row.get("max_discharge_volume") else None,
                "require_pre_discharge_treatment": row.get("require_pre_discharge_treatment", "false").strip().lower() in ("true", "1", "yes"),
                "remark": row.get("remark", "").strip()
            }
            ports.append(port)
        return ports

    @staticmethod
    def parse_discharge_rules_csv(file_content: bytes) -> List[Dict[str, Any]]:
        content = file_content.decode('utf-8-sig')
        reader = csv.DictReader(io.StringIO(content))
        rules = []
        for row in reader:
            applicable_regions = []
            if row.get("applicable_regions"):
                applicable_regions = [r.strip() for r in row["applicable_regions"].split(";") if r.strip()]

            rule = {
                "rule_code": row.get("rule_code", "").strip(),
                "rule_name": row.get("rule_name", "").strip(),
                "rule_type": row.get("rule_type", "").strip(),
                "description": row.get("description", "").strip(),
                "max_microbe_per_ml": float(row["max_microbe_per_ml"]) if row.get("max_microbe_per_ml") else None,
                "min_sample_validity_hours": int(row["min_sample_validity_hours"]) if row.get("min_sample_validity_hours") else None,
                "require_ballast_exchange": row.get("require_ballast_exchange", "false").strip().lower() in ("true", "1", "yes"),
                "min_exchange_depth_meters": float(row["min_exchange_depth_meters"]) if row.get("min_exchange_depth_meters") else None,
                "applicable_regions": applicable_regions,
                "is_active": row.get("is_active", "true").strip().lower() in ("true", "1", "yes"),
                "priority": int(row.get("priority", 0)) if row.get("priority") else 0
            }
            rules.append(rule)
        return rules

    @staticmethod
    def validate_port_whitelist_csv(ports: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
        errors = []
        seen_codes = set()

        for i, port in enumerate(ports, start=2):
            if not port["port_code"]:
                errors.append(f"第 {i} 行: port_code 不能为空")
            elif port["port_code"] in seen_codes:
                errors.append(f"第 {i} 行: port_code '{port['port_code']}' 重复")
            else:
                seen_codes.add(port["port_code"])

            if not port["port_name"]:
                errors.append(f"第 {i} 行: port_name 不能为空")

        return len(errors) == 0, errors

    @staticmethod
    def validate_discharge_rules_csv(rules: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
        errors = []
        seen_codes = set()

        for i, rule in enumerate(rules, start=2):
            if not rule["rule_code"]:
                errors.append(f"第 {i} 行: rule_code 不能为空")
            elif rule["rule_code"] in seen_codes:
                errors.append(f"第 {i} 行: rule_code '{rule['rule_code']}' 重复")
            else:
                seen_codes.add(rule["rule_code"])

            if not rule["rule_name"]:
                errors.append(f"第 {i} 行: rule_name 不能为空")

        return len(errors) == 0, errors
