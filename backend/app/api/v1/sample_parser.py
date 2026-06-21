from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.core.database import get_db
from app.services.sample_parser import SampleMessageParser
from app.services.crud_service import VesselService, VoyageService, TankService, SampleService
from app import schemas
from datetime import datetime

router = APIRouter()


class ParseMessageRequest(BaseModel):
    message: str
    format: str = "auto"


class ParseMessageResponse(BaseModel):
    success: bool
    format_detected: str
    data: dict = {}
    error: str = ""


class RegisterSampleRequest(BaseModel):
    message: str
    format: str = "auto"


@router.post("/parse", response_model=ParseMessageResponse)
def parse_sample_message(request: ParseMessageRequest):
    try:
        if request.format == "auto":
            fmt = SampleMessageParser.detect_format(request.message)
        else:
            fmt = request.format

        if fmt == "json":
            parsed = SampleMessageParser.parse_json(request.message)
        elif fmt == "xml":
            parsed = SampleMessageParser.parse_xml(request.message)
        elif fmt == "csv":
            parsed = SampleMessageParser.parse_csv_line(request.message)
        else:
            return ParseMessageResponse(
                success=False,
                format_detected=fmt,
                error=f"Unsupported format: {fmt}"
            )

        return ParseMessageResponse(
            success=True,
            format_detected=fmt,
            data=parsed.model_dump()
        )
    except Exception as e:
        return ParseMessageResponse(
            success=False,
            format_detected="unknown",
            error=str(e)
        )


@router.post("/register")
def register_sample_from_message(
    request: RegisterSampleRequest,
    db: Session = Depends(get_db)
):
    try:
        parsed = SampleMessageParser.parse_auto(request.message)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Message parse error: {str(e)}")

    vessel = VesselService.get_vessel_by_imo(db, parsed.vessel_imo)
    if not vessel:
        raise HTTPException(
            status_code=404,
            detail=f"Vessel with IMO {parsed.vessel_imo} not found"
        )

    voyage = VoyageService.get_voyage_by_number(db, parsed.voyage_number)
    if not voyage:
        raise HTTPException(
            status_code=404,
            detail=f"Voyage {parsed.voyage_number} not found"
        )

    tank = TankService.get_tank_by_code(db, vessel.id, parsed.tank_code)
    if not tank:
        raise HTTPException(
            status_code=404,
            detail=f"Tank {parsed.tank_code} not found for vessel {vessel.name}"
        )

    sample_code = parsed.message_id if parsed.message_id else f"SMP-{parsed.vessel_imo}-{parsed.voyage_number}-{parsed.tank_code}"

    existing_sample = SampleService.get_sample_by_code(db, sample_code)
    if existing_sample:
        raise HTTPException(
            status_code=400,
            detail=f"Sample with code {sample_code} already exists"
        )

    try:
        sampling_time = datetime.fromisoformat(parsed.sampling_time.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        sampling_time = datetime.utcnow()

    sample_in = schemas.SampleCreate(
        sample_code=sample_code,
        vessel_id=vessel.id,
        voyage_id=voyage.id,
        tank_id=tank.id,
        sampling_point=parsed.sampling_point,
        sampling_time=sampling_time,
        sampling_timezone=parsed.sampling_timezone,
        sampler_name=parsed.sampler_name,
        sample_volume_liters=parsed.sample_volume_liters,
        water_temperature=parsed.water_temperature,
        salinity=parsed.salinity,
        ph=parsed.ph,
        turbidity=parsed.turbidity,
        status="collected",
        sample_metadata=parsed.metadata
    )

    sample = SampleService.create_sample(db, sample_in)

    return {
        "success": True,
        "sample": sample,
        "vessel": vessel,
        "voyage": voyage,
        "tank": tank
    }
