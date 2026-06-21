from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_
from app.models import Vessel, Voyage, Tank, Sample
from app import schemas


class VesselService:
    @staticmethod
    def get_vessel(db: Session, vessel_id: int) -> Optional[Vessel]:
        return db.query(Vessel).filter(Vessel.id == vessel_id).first()

    @staticmethod
    def get_vessel_by_imo(db: Session, imo_number: str) -> Optional[Vessel]:
        return db.query(Vessel).filter(Vessel.imo_number == imo_number).first()

    @staticmethod
    def list_vessels(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        keyword: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[Vessel]:
        query = db.query(Vessel)
        if keyword:
            query = query.filter(or_(
                Vessel.name.contains(keyword),
                Vessel.imo_number.contains(keyword)
            ))
        if status:
            query = query.filter(Vessel.status == status)
        return query.order_by(desc(Vessel.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_vessels(db: Session, keyword: Optional[str] = None, status: Optional[str] = None) -> int:
        query = db.query(Vessel)
        if keyword:
            query = query.filter(or_(
                Vessel.name.contains(keyword),
                Vessel.imo_number.contains(keyword)
            ))
        if status:
            query = query.filter(Vessel.status == status)
        return query.count()

    @staticmethod
    def create_vessel(db: Session, vessel_in: schemas.VesselCreate) -> Vessel:
        vessel = Vessel(**vessel_in.model_dump())
        db.add(vessel)
        db.commit()
        db.refresh(vessel)
        return vessel

    @staticmethod
    def update_vessel(db: Session, vessel_id: int, vessel_in: schemas.VesselUpdate) -> Optional[Vessel]:
        vessel = VesselService.get_vessel(db, vessel_id)
        if not vessel:
            return None
        update_data = vessel_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(vessel, key, value)
        db.commit()
        db.refresh(vessel)
        return vessel

    @staticmethod
    def delete_vessel(db: Session, vessel_id: int) -> bool:
        vessel = VesselService.get_vessel(db, vessel_id)
        if not vessel:
            return False
        db.delete(vessel)
        db.commit()
        return True


class VoyageService:
    @staticmethod
    def get_voyage(db: Session, voyage_id: int) -> Optional[Voyage]:
        return db.query(Voyage).filter(Voyage.id == voyage_id).first()

    @staticmethod
    def get_voyage_by_number(db: Session, voyage_number: str) -> Optional[Voyage]:
        return db.query(Voyage).filter(Voyage.voyage_number == voyage_number).first()

    @staticmethod
    def list_voyages(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        vessel_id: Optional[int] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> List[Voyage]:
        query = db.query(Voyage)
        if vessel_id:
            query = query.filter(Voyage.vessel_id == vessel_id)
        if status:
            query = query.filter(Voyage.status == status)
        if keyword:
            query = query.filter(or_(
                Voyage.voyage_number.contains(keyword),
                Voyage.departure_port.contains(keyword),
                Voyage.arrival_port.contains(keyword)
            ))
        return query.order_by(desc(Voyage.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_voyages(
        db: Session,
        vessel_id: Optional[int] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> int:
        query = db.query(Voyage)
        if vessel_id:
            query = query.filter(Voyage.vessel_id == vessel_id)
        if status:
            query = query.filter(Voyage.status == status)
        if keyword:
            query = query.filter(or_(
                Voyage.voyage_number.contains(keyword),
                Voyage.departure_port.contains(keyword),
                Voyage.arrival_port.contains(keyword)
            ))
        return query.count()

    @staticmethod
    def create_voyage(db: Session, voyage_in: schemas.VoyageCreate) -> Voyage:
        voyage = Voyage(**voyage_in.model_dump())
        db.add(voyage)
        db.commit()
        db.refresh(voyage)
        return voyage

    @staticmethod
    def update_voyage(db: Session, voyage_id: int, voyage_in: schemas.VoyageUpdate) -> Optional[Voyage]:
        voyage = VoyageService.get_voyage(db, voyage_id)
        if not voyage:
            return None
        update_data = voyage_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(voyage, key, value)
        db.commit()
        db.refresh(voyage)
        return voyage

    @staticmethod
    def delete_voyage(db: Session, voyage_id: int) -> bool:
        voyage = VoyageService.get_voyage(db, voyage_id)
        if not voyage:
            return False
        db.delete(voyage)
        db.commit()
        return True


class TankService:
    @staticmethod
    def get_tank(db: Session, tank_id: int) -> Optional[Tank]:
        return db.query(Tank).filter(Tank.id == tank_id).first()

    @staticmethod
    def get_tank_by_code(db: Session, vessel_id: int, tank_code: str) -> Optional[Tank]:
        return db.query(Tank).filter(
            Tank.vessel_id == vessel_id,
            Tank.tank_code == tank_code
        ).first()

    @staticmethod
    def list_tanks(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        vessel_id: Optional[int] = None,
        tank_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> List[Tank]:
        query = db.query(Tank)
        if vessel_id:
            query = query.filter(Tank.vessel_id == vessel_id)
        if tank_type:
            query = query.filter(Tank.tank_type == tank_type)
        if is_active is not None:
            query = query.filter(Tank.is_active == is_active)
        return query.order_by(desc(Tank.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_tanks(
        db: Session,
        vessel_id: Optional[int] = None,
        tank_type: Optional[str] = None,
        is_active: Optional[bool] = None
    ) -> int:
        query = db.query(Tank)
        if vessel_id:
            query = query.filter(Tank.vessel_id == vessel_id)
        if tank_type:
            query = query.filter(Tank.tank_type == tank_type)
        if is_active is not None:
            query = query.filter(Tank.is_active == is_active)
        return query.count()

    @staticmethod
    def create_tank(db: Session, tank_in: schemas.TankCreate) -> Tank:
        tank = Tank(**tank_in.model_dump())
        db.add(tank)
        db.commit()
        db.refresh(tank)
        return tank

    @staticmethod
    def update_tank(db: Session, tank_id: int, tank_in: schemas.TankUpdate) -> Optional[Tank]:
        tank = TankService.get_tank(db, tank_id)
        if not tank:
            return None
        update_data = tank_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(tank, key, value)
        db.commit()
        db.refresh(tank)
        return tank

    @staticmethod
    def delete_tank(db: Session, tank_id: int) -> bool:
        tank = TankService.get_tank(db, tank_id)
        if not tank:
            return False
        db.delete(tank)
        db.commit()
        return True


class SampleService:
    @staticmethod
    def get_sample(db: Session, sample_id: int) -> Optional[Sample]:
        return db.query(Sample).filter(Sample.id == sample_id).first()

    @staticmethod
    def get_sample_by_code(db: Session, sample_code: str) -> Optional[Sample]:
        return db.query(Sample).filter(Sample.sample_code == sample_code).first()

    @staticmethod
    def list_samples(
        db: Session,
        skip: int = 0,
        limit: int = 100,
        vessel_id: Optional[int] = None,
        voyage_id: Optional[int] = None,
        tank_id: Optional[int] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> List[Sample]:
        query = db.query(Sample)
        if vessel_id:
            query = query.filter(Sample.vessel_id == vessel_id)
        if voyage_id:
            query = query.filter(Sample.voyage_id == voyage_id)
        if tank_id:
            query = query.filter(Sample.tank_id == tank_id)
        if status:
            query = query.filter(Sample.status == status)
        if keyword:
            query = query.filter(or_(
                Sample.sample_code.contains(keyword),
                Sample.sampling_point.contains(keyword)
            ))
        return query.order_by(desc(Sample.created_at)).offset(skip).limit(limit).all()

    @staticmethod
    def count_samples(
        db: Session,
        vessel_id: Optional[int] = None,
        voyage_id: Optional[int] = None,
        tank_id: Optional[int] = None,
        status: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> int:
        query = db.query(Sample)
        if vessel_id:
            query = query.filter(Sample.vessel_id == vessel_id)
        if voyage_id:
            query = query.filter(Sample.voyage_id == voyage_id)
        if tank_id:
            query = query.filter(Sample.tank_id == tank_id)
        if status:
            query = query.filter(Sample.status == status)
        if keyword:
            query = query.filter(or_(
                Sample.sample_code.contains(keyword),
                Sample.sampling_point.contains(keyword)
            ))
        return query.count()

    @staticmethod
    def create_sample(db: Session, sample_in: schemas.SampleCreate) -> Sample:
        sample = Sample(**sample_in.model_dump())
        db.add(sample)
        db.commit()
        db.refresh(sample)
        return sample

    @staticmethod
    def update_sample(db: Session, sample_id: int, sample_in: schemas.SampleUpdate) -> Optional[Sample]:
        sample = SampleService.get_sample(db, sample_id)
        if not sample:
            return None
        update_data = sample_in.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(sample, key, value)
        db.commit()
        db.refresh(sample)
        return sample

    @staticmethod
    def delete_sample(db: Session, sample_id: int) -> bool:
        sample = SampleService.get_sample(db, sample_id)
        if not sample:
            return False
        db.delete(sample)
        db.commit()
        return True
