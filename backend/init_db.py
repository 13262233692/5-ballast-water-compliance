import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import Base, engine, SessionLocal
from app.models import (
    Vessel, Voyage, Tank, Sample, InspectionImage,
    InspectionTask, DischargeReport, DischargeReportItem,
    PortWhitelist, DischargeRule
)


def init_database():
    Base.metadata.create_all(bind=engine)
    print("数据库表创建完成")


def seed_sample_data():
    db = SessionLocal()
    try:
        if db.query(Vessel).count() > 0:
            print("数据库已有数据，跳过初始化")
            return

        vessel1 = Vessel(
            imo_number="IMO9700001",
            name="远洋先锋号",
            flag="中国",
            gross_tonnage=75000.0,
            deadweight=120000.0,
            year_built=2018,
            ship_type="散货船",
            status="active",
            contact_info={"operator": "中远海运", "phone": "+86-10-12345678"}
        )
        vessel2 = Vessel(
            imo_number="IMO9700002",
            name="海洋之星号",
            flag="巴拿马",
            gross_tonnage=60000.0,
            deadweight=95000.0,
            year_built=2020,
            ship_type="集装箱船",
            status="active",
            contact_info={"operator": "马士基", "phone": "+45-33-123456"}
        )
        db.add_all([vessel1, vessel2])
        db.flush()

        voyage1 = Voyage(
            vessel_id=vessel1.id,
            voyage_number="VOY-2024-001",
            departure_port="上海",
            departure_time=datetime.utcnow() - timedelta(days=10),
            arrival_port="鹿特丹",
            arrival_time=datetime.utcnow() + timedelta(days=20),
            status="in_progress",
            captain_name="张建国",
            crew_count=22,
            cargo_description="煤炭、铁矿石"
        )
        voyage2 = Voyage(
            vessel_id=vessel2.id,
            voyage_number="VOY-2024-002",
            departure_port="新加坡",
            departure_time=datetime.utcnow() - timedelta(days=5),
            arrival_port="洛杉矶",
            arrival_time=datetime.utcnow() + timedelta(days=15),
            status="in_progress",
            captain_name="李伟",
            crew_count=18,
            cargo_description="电子产品、日用品"
        )
        db.add_all([voyage1, voyage2])
        db.flush()

        tanks_v1 = [
            Tank(vessel_id=vessel1.id, tank_code="TK-01", tank_name="1号压载舱", tank_type="ballast", capacity_cubic_meters=8500.0, location="船首左舷"),
            Tank(vessel_id=vessel1.id, tank_code="TK-02", tank_name="2号压载舱", tank_type="ballast", capacity_cubic_meters=8500.0, location="船首右舷"),
            Tank(vessel_id=vessel1.id, tank_code="TK-03", tank_name="3号压载舱", tank_type="ballast", capacity_cubic_meters=12000.0, location="船中左舷"),
            Tank(vessel_id=vessel1.id, tank_code="TK-04", tank_name="4号压载舱", tank_type="ballast", capacity_cubic_meters=12000.0, location="船中右舷"),
            Tank(vessel_id=vessel1.id, tank_code="TK-05", tank_name="5号压载舱", tank_type="ballast", capacity_cubic_meters=9000.0, location="船尾左舷"),
            Tank(vessel_id=vessel1.id, tank_code="TK-06", tank_name="6号压载舱", tank_type="ballast", capacity_cubic_meters=9000.0, location="船尾右舷"),
        ]
        tanks_v2 = [
            Tank(vessel_id=vessel2.id, tank_code="TK-A1", tank_name="A1压载舱", tank_type="ballast", capacity_cubic_meters=6000.0, location="船首"),
            Tank(vessel_id=vessel2.id, tank_code="TK-A2", tank_name="A2压载舱", tank_type="ballast", capacity_cubic_meters=8000.0, location="船中"),
            Tank(vessel_id=vessel2.id, tank_code="TK-A3", tank_name="A3压载舱", tank_type="ballast", capacity_cubic_meters=7000.0, location="船尾"),
        ]
        db.add_all(tanks_v1 + tanks_v2)
        db.flush()

        samples = [
            Sample(
                sample_code="SMP-2024-001",
                vessel_id=vessel1.id,
                voyage_id=voyage1.id,
                tank_id=tanks_v1[0].id,
                sampling_point="压载舱进水口",
                sampling_time=datetime.utcnow() - timedelta(hours=12),
                sampling_timezone="UTC",
                sampler_name="王明",
                sample_volume_liters=2.0,
                water_temperature=18.5,
                salinity=34.5,
                ph=7.9,
                turbidity=5.2,
                status="reviewed",
                microbe_count_estimate=8
            ),
            Sample(
                sample_code="SMP-2024-002",
                vessel_id=vessel1.id,
                voyage_id=voyage1.id,
                tank_id=tanks_v1[2].id,
                sampling_point="压载舱中部",
                sampling_time=datetime.utcnow() - timedelta(hours=10),
                sampling_timezone="UTC",
                sampler_name="王明",
                sample_volume_liters=2.0,
                water_temperature=19.0,
                salinity=34.8,
                ph=8.0,
                turbidity=4.8,
                status="analyzed",
                microbe_count_estimate=12
            ),
            Sample(
                sample_code="SMP-2024-003",
                vessel_id=vessel2.id,
                voyage_id=voyage2.id,
                tank_id=tanks_v2[1].id,
                sampling_point="压载舱排水口",
                sampling_time=datetime.utcnow() - timedelta(hours=6),
                sampling_timezone="Asia/Singapore",
                sampler_name="李芳",
                sample_volume_liters=1.5,
                water_temperature=28.0,
                salinity=33.5,
                ph=7.6,
                turbidity=12.5,
                status="in_analysis",
                microbe_count_estimate=None
            ),
        ]
        db.add_all(samples)
        db.flush()

        ports = [
            PortWhitelist(port_code="CNSHA", port_name="上海港", country="中国", region="华东", is_active=True, max_microbe_count=10, max_discharge_volume=50000, require_pre_discharge_treatment=True),
            PortWhitelist(port_code="CNNGB", port_name="宁波舟山港", country="中国", region="华东", is_active=True, max_microbe_count=10, max_discharge_volume=45000),
            PortWhitelist(port_code="CNSZX", port_name="深圳港", country="中国", region="华南", is_active=True, max_microbe_count=12, max_discharge_volume=40000),
            PortWhitelist(port_code="NLRTM", port_name="鹿特丹港", country="荷兰", region="欧洲", is_active=True, max_microbe_count=8, max_discharge_volume=80000, require_pre_discharge_treatment=True),
            PortWhitelist(port_code="DEHAM", port_name="汉堡港", country="德国", region="欧洲", is_active=True, max_microbe_count=8, max_discharge_volume=60000, require_pre_discharge_treatment=True),
            PortWhitelist(port_code="USNYC", port_name="纽约港", country="美国", region="北美", is_active=True, max_microbe_count=10, max_discharge_volume=55000, require_pre_discharge_treatment=True),
            PortWhitelist(port_code="SGSIN", port_name="新加坡港", country="新加坡", region="东南亚", is_active=True, max_microbe_count=15, max_discharge_volume=60000),
        ]
        db.add_all(ports)

        rules = [
            DischargeRule(rule_code="IMO-D2", rule_name="IMO D-2标准", rule_type="international", description="国际海事组织D-2标准", max_microbe_per_ml=10, min_sample_validity_hours=24, require_ballast_exchange=True, min_exchange_depth_meters=200, applicable_regions=["太平洋", "大西洋", "印度洋", "地中海"], is_active=True, priority=100),
            DischargeRule(rule_code="CHINA-GB", rule_name="中国国家标准", rule_type="national", description="GB/T 34921-2017", max_microbe_per_ml=10, min_sample_validity_hours=24, require_ballast_exchange=True, min_exchange_depth_meters=100, applicable_regions=["中国"], is_active=True, priority=95),
            DischargeRule(rule_code="EU-BWM", rule_name="欧盟压载水管理标准", rule_type="regional", description="欧盟BWM条例", max_microbe_per_ml=8, min_sample_validity_hours=24, require_ballast_exchange=True, min_exchange_depth_meters=200, applicable_regions=["欧盟", "欧洲"], is_active=True, priority=85),
        ]
        db.add_all(rules)

        db.commit()
        print("示例数据初始化完成")
        print(f"- 船舶: {db.query(Vessel).count()} 艘")
        print(f"- 航次: {db.query(Voyage).count()} 个")
        print(f"- 压载舱: {db.query(Tank).count()} 个")
        print(f"- 采样记录: {db.query(Sample).count()} 条")
        print(f"- 港口白名单: {db.query(PortWhitelist).count()} 个")
        print(f"- 排放规则: {db.query(DischargeRule).count()} 条")

    except Exception as e:
        db.rollback()
        print(f"初始化失败: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    print("开始初始化数据库...")
    init_database()
    seed_sample_data()
    print("数据库初始化完成")
