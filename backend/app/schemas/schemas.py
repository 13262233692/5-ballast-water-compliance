from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict


class VesselBase(BaseModel):
    imo_number: str = Field(..., max_length=20)
    name: str = Field(..., max_length=100)
    flag: Optional[str] = None
    gross_tonnage: Optional[float] = None
    deadweight: Optional[float] = None
    year_built: Optional[int] = None
    ship_type: Optional[str] = None
    status: Optional[str] = "active"
    contact_info: Optional[Dict[str, Any]] = None
    remark: Optional[str] = None


class VesselCreate(VesselBase):
    pass


class VesselUpdate(BaseModel):
    name: Optional[str] = None
    flag: Optional[str] = None
    gross_tonnage: Optional[float] = None
    deadweight: Optional[float] = None
    year_built: Optional[int] = None
    ship_type: Optional[str] = None
    status: Optional[str] = None
    contact_info: Optional[Dict[str, Any]] = None
    remark: Optional[str] = None


class Vessel(VesselBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class VoyageBase(BaseModel):
    vessel_id: int
    voyage_number: str
    departure_port: Optional[str] = None
    departure_time: Optional[datetime] = None
    arrival_port: Optional[str] = None
    arrival_time: Optional[datetime] = None
    status: Optional[str] = "planned"
    captain_name: Optional[str] = None
    crew_count: Optional[int] = None
    cargo_description: Optional[str] = None
    remark: Optional[str] = None


class VoyageCreate(VoyageBase):
    pass


class VoyageUpdate(BaseModel):
    departure_port: Optional[str] = None
    departure_time: Optional[datetime] = None
    arrival_port: Optional[str] = None
    arrival_time: Optional[datetime] = None
    status: Optional[str] = None
    captain_name: Optional[str] = None
    crew_count: Optional[int] = None
    cargo_description: Optional[str] = None
    remark: Optional[str] = None


class Voyage(VoyageBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class TankBase(BaseModel):
    vessel_id: int
    tank_code: str
    tank_name: Optional[str] = None
    tank_type: Optional[str] = "ballast"
    capacity_cubic_meters: float
    location: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = True


class TankCreate(TankBase):
    pass


class TankUpdate(BaseModel):
    tank_name: Optional[str] = None
    tank_type: Optional[str] = None
    capacity_cubic_meters: Optional[float] = None
    location: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class Tank(TankBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SampleBase(BaseModel):
    sample_code: str
    vessel_id: int
    voyage_id: int
    tank_id: int
    sampling_point: str
    sampling_time: datetime
    sampling_timezone: Optional[str] = "UTC"
    sampler_name: Optional[str] = None
    sample_volume_liters: Optional[float] = None
    water_temperature: Optional[float] = None
    salinity: Optional[float] = None
    ph: Optional[float] = None
    turbidity: Optional[float] = None
    status: Optional[str] = "collected"
    microbe_count_estimate: Optional[int] = None
    remark: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class SampleCreate(SampleBase):
    pass


class SampleUpdate(BaseModel):
    sampling_point: Optional[str] = None
    sampling_time: Optional[datetime] = None
    sampling_timezone: Optional[str] = None
    sampler_name: Optional[str] = None
    sample_volume_liters: Optional[float] = None
    water_temperature: Optional[float] = None
    salinity: Optional[float] = None
    ph: Optional[float] = None
    turbidity: Optional[float] = None
    status: Optional[str] = None
    microbe_count_estimate: Optional[int] = None
    remark: Optional[str] = None
    sample_metadata: Optional[Dict[str, Any]] = None


class Sample(SampleBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class SampleWithDetail(Sample):
    tank: Optional[Tank] = None
    image_count: Optional[int] = None


class InspectionImageBase(BaseModel):
    image_key: str
    sample_id: int
    file_name: str
    file_size_bytes: Optional[int] = None
    content_type: Optional[str] = None
    file_hash_sha256: str
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    magnification: Optional[str] = None
    capture_device: Optional[str] = None
    capture_time: Optional[datetime] = None
    uploaded_by: Optional[str] = None
    remark: Optional[str] = None


class InspectionImageCreate(InspectionImageBase):
    pass


class InspectionImage(InspectionImageBase):
    id: int
    uploaded_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InspectionTaskBase(BaseModel):
    task_code: str
    sample_id: int
    image_id: Optional[int] = None
    status: Optional[str] = "pending"
    microbe_count: Optional[int] = 0
    image_quality_score: Optional[float] = None
    review_status: Optional[str] = "pending"
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_comment: Optional[str] = None
    detection_details: Optional[List[Dict[str, Any]]] = None
    priority: Optional[int] = 0


class InspectionTaskCreate(InspectionTaskBase):
    pass


class InspectionTaskUpdate(BaseModel):
    status: Optional[str] = None
    microbe_count: Optional[int] = None
    image_quality_score: Optional[float] = None
    review_status: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_comment: Optional[str] = None
    detection_details: Optional[List[Dict[str, Any]]] = None


class InspectionTask(InspectionTaskBase):
    id: int
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class DischargeReportItemBase(BaseModel):
    tank_id: Optional[int] = None
    sample_id: Optional[int] = None
    tank_code: Optional[str] = None
    discharge_volume: Optional[float] = None
    microbe_count: Optional[int] = None
    is_compliant: Optional[bool] = None
    remark: Optional[str] = None


class DischargeReportItemCreate(DischargeReportItemBase):
    pass


class DischargeReportItem(DischargeReportItemBase):
    id: int

    model_config = ConfigDict(from_attributes=True)


class DischargeReportBase(BaseModel):
    report_number: str
    vessel_id: int
    voyage_id: int
    discharge_port: str
    discharge_port_code: Optional[str] = None
    discharge_time: Optional[datetime] = None
    total_discharge_volume: Optional[float] = None
    status: Optional[str] = "draft"
    compliance_result: Optional[bool] = None
    compliance_details: Optional[Dict[str, Any]] = None
    submitted_by: Optional[str] = None
    port_authority: Optional[str] = None
    remark: Optional[str] = None
    report_items: Optional[List[DischargeReportItemCreate]] = None


class DischargeReportCreate(DischargeReportBase):
    pass


class DischargeReportUpdate(BaseModel):
    discharge_port: Optional[str] = None
    discharge_port_code: Optional[str] = None
    discharge_time: Optional[datetime] = None
    total_discharge_volume: Optional[float] = None
    status: Optional[str] = None
    compliance_result: Optional[bool] = None
    compliance_details: Optional[Dict[str, Any]] = None
    submitted_by: Optional[str] = None
    port_authority: Optional[str] = None
    remark: Optional[str] = None


class DischargeReport(DischargeReportBase):
    id: int
    submitted_at: Optional[datetime] = None
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    report_items: Optional[List[DischargeReportItem]] = None

    model_config = ConfigDict(from_attributes=True)


class PortWhitelistBase(BaseModel):
    port_code: str
    port_name: str
    country: Optional[str] = None
    region: Optional[str] = None
    is_active: Optional[bool] = True
    max_microbe_count: Optional[int] = None
    max_discharge_volume: Optional[float] = None
    require_pre_discharge_treatment: Optional[bool] = False
    special_requirements: Optional[Dict[str, Any]] = None
    remark: Optional[str] = None


class PortWhitelistCreate(PortWhitelistBase):
    pass


class PortWhitelistUpdate(BaseModel):
    port_name: Optional[str] = None
    country: Optional[str] = None
    region: Optional[str] = None
    is_active: Optional[bool] = None
    max_microbe_count: Optional[int] = None
    max_discharge_volume: Optional[float] = None
    require_pre_discharge_treatment: Optional[bool] = None
    special_requirements: Optional[Dict[str, Any]] = None
    remark: Optional[str] = None


class PortWhitelist(PortWhitelistBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class DischargeRuleBase(BaseModel):
    rule_code: str
    rule_name: str
    rule_type: Optional[str] = None
    description: Optional[str] = None
    max_microbe_per_ml: Optional[float] = None
    min_sample_validity_hours: Optional[int] = None
    require_ballast_exchange: Optional[bool] = False
    min_exchange_depth_meters: Optional[float] = None
    applicable_regions: Optional[List[str]] = None
    is_active: Optional[bool] = True
    priority: Optional[int] = 0


class DischargeRuleCreate(DischargeRuleBase):
    pass


class DischargeRuleUpdate(BaseModel):
    rule_name: Optional[str] = None
    rule_type: Optional[str] = None
    description: Optional[str] = None
    max_microbe_per_ml: Optional[float] = None
    min_sample_validity_hours: Optional[int] = None
    require_ballast_exchange: Optional[bool] = None
    min_exchange_depth_meters: Optional[float] = None
    applicable_regions: Optional[List[str]] = None
    is_active: Optional[bool] = None
    priority: Optional[int] = None


class DischargeRule(DischargeRuleBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: List[Any]


class AuditExportCreate(BaseModel):
    voyage_id: int
    discharge_port: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    request_by: Optional[str] = None
    max_retries: Optional[int] = 3


class AuditExportBase(BaseModel):
    export_code: str
    voyage_id: int
    request_by: Optional[str] = None
    filters: Optional[Dict[str, Any]] = None
    status: str = "pending"
    progress_percent: int = 0
    total_samples: int = 0
    total_images: int = 0
    total_reports: int = 0
    output_file_key: Optional[str] = None
    output_file_size_bytes: Optional[int] = None
    output_file_hash_sha256: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


class AuditExportTask(AuditExportBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class AuditExportRetry(BaseModel):
    request_by: Optional[str] = None
