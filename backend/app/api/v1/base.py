from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional, List
from app.core.database import get_db
from app import schemas
from app.services.crud_service import VesselService, VoyageService, TankService, SampleService

router = APIRouter()


@router.get("/vessels", response_model=List[schemas.Vessel])
def list_vessels(
    skip: int = 0,
    limit: int = 100,
    keyword: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return VesselService.list_vessels(db, skip=skip, limit=limit, keyword=keyword, status=status)


@router.get("/vessels/{vessel_id}", response_model=schemas.Vessel)
def get_vessel(vessel_id: int, db: Session = Depends(get_db)):
    vessel = VesselService.get_vessel(db, vessel_id)
    if not vessel:
        raise HTTPException(status_code=404, detail="Vessel not found")
    return vessel


@router.post("/vessels", response_model=schemas.Vessel)
def create_vessel(vessel_in: schemas.VesselCreate, db: Session = Depends(get_db)):
    existing = VesselService.get_vessel_by_imo(db, vessel_in.imo_number)
    if existing:
        raise HTTPException(status_code=400, detail="Vessel with this IMO number already exists")
    return VesselService.create_vessel(db, vessel_in)


@router.put("/vessels/{vessel_id}", response_model=schemas.Vessel)
def update_vessel(vessel_id: int, vessel_in: schemas.VesselUpdate, db: Session = Depends(get_db)):
    vessel = VesselService.update_vessel(db, vessel_id, vessel_in)
    if not vessel:
        raise HTTPException(status_code=404, detail="Vessel not found")
    return vessel


@router.delete("/vessels/{vessel_id}")
def delete_vessel(vessel_id: int, db: Session = Depends(get_db)):
    success = VesselService.delete_vessel(db, vessel_id)
    if not success:
        raise HTTPException(status_code=404, detail="Vessel not found")
    return {"message": "Vessel deleted successfully"}


@router.get("/voyages", response_model=List[schemas.Voyage])
def list_voyages(
    skip: int = 0,
    limit: int = 100,
    vessel_id: Optional[int] = None,
    status: Optional[str] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return VoyageService.list_voyages(db, skip=skip, limit=limit, vessel_id=vessel_id, status=status, keyword=keyword)


@router.get("/voyages/{voyage_id}", response_model=schemas.Voyage)
def get_voyage(voyage_id: int, db: Session = Depends(get_db)):
    voyage = VoyageService.get_voyage(db, voyage_id)
    if not voyage:
        raise HTTPException(status_code=404, detail="Voyage not found")
    return voyage


@router.post("/voyages", response_model=schemas.Voyage)
def create_voyage(voyage_in: schemas.VoyageCreate, db: Session = Depends(get_db)):
    return VoyageService.create_voyage(db, voyage_in)


@router.put("/voyages/{voyage_id}", response_model=schemas.Voyage)
def update_voyage(voyage_id: int, voyage_in: schemas.VoyageUpdate, db: Session = Depends(get_db)):
    voyage = VoyageService.update_voyage(db, voyage_id, voyage_in)
    if not voyage:
        raise HTTPException(status_code=404, detail="Voyage not found")
    return voyage


@router.delete("/voyages/{voyage_id}")
def delete_voyage(voyage_id: int, db: Session = Depends(get_db)):
    success = VoyageService.delete_voyage(db, voyage_id)
    if not success:
        raise HTTPException(status_code=404, detail="Voyage not found")
    return {"message": "Voyage deleted successfully"}


@router.get("/tanks", response_model=List[schemas.Tank])
def list_tanks(
    skip: int = 0,
    limit: int = 100,
    vessel_id: Optional[int] = None,
    tank_type: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    return TankService.list_tanks(db, skip=skip, limit=limit, vessel_id=vessel_id, tank_type=tank_type, is_active=is_active)


@router.get("/tanks/{tank_id}", response_model=schemas.Tank)
def get_tank(tank_id: int, db: Session = Depends(get_db)):
    tank = TankService.get_tank(db, tank_id)
    if not tank:
        raise HTTPException(status_code=404, detail="Tank not found")
    return tank


@router.post("/tanks", response_model=schemas.Tank)
def create_tank(tank_in: schemas.TankCreate, db: Session = Depends(get_db)):
    return TankService.create_tank(db, tank_in)


@router.put("/tanks/{tank_id}", response_model=schemas.Tank)
def update_tank(tank_id: int, tank_in: schemas.TankUpdate, db: Session = Depends(get_db)):
    tank = TankService.update_tank(db, tank_id, tank_in)
    if not tank:
        raise HTTPException(status_code=404, detail="Tank not found")
    return tank


@router.delete("/tanks/{tank_id}")
def delete_tank(tank_id: int, db: Session = Depends(get_db)):
    success = TankService.delete_tank(db, tank_id)
    if not success:
        raise HTTPException(status_code=404, detail="Tank not found")
    return {"message": "Tank deleted successfully"}


@router.get("/samples", response_model=List[schemas.Sample])
def list_samples(
    skip: int = 0,
    limit: int = 100,
    vessel_id: Optional[int] = None,
    voyage_id: Optional[int] = None,
    tank_id: Optional[int] = None,
    status: Optional[str] = None,
    keyword: Optional[str] = None,
    db: Session = Depends(get_db)
):
    return SampleService.list_samples(
        db, skip=skip, limit=limit, vessel_id=vessel_id,
        voyage_id=voyage_id, tank_id=tank_id, status=status, keyword=keyword
    )


@router.get("/samples/{sample_id}", response_model=schemas.Sample)
def get_sample(sample_id: int, db: Session = Depends(get_db)):
    sample = SampleService.get_sample(db, sample_id)
    if not sample:
        raise HTTPException(status_code=404, detail="Sample not found")
    return sample


@router.post("/samples", response_model=schemas.Sample)
def create_sample(sample_in: schemas.SampleCreate, db: Session = Depends(get_db)):
    existing = SampleService.get_sample_by_code(db, sample_in.sample_code)
    if existing:
        raise HTTPException(status_code=400, detail="Sample with this code already exists")
    return SampleService.create_sample(db, sample_in)


@router.put("/samples/{sample_id}", response_model=schemas.Sample)
def update_sample(sample_id: int, sample_in: schemas.SampleUpdate, db: Session = Depends(get_db)):
    sample = SampleService.update_sample(db, sample_id, sample_in)
    if not sample:
        raise HTTPException(status_code=404, detail="Sample not found")
    return sample


@router.delete("/samples/{sample_id}")
def delete_sample(sample_id: int, db: Session = Depends(get_db)):
    success = SampleService.delete_sample(db, sample_id)
    if not success:
        raise HTTPException(status_code=404, detail="Sample not found")
    return {"message": "Sample deleted successfully"}
