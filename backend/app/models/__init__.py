from sqlalchemy import Column, Integer, String, DateTime, Text, Float, Boolean, ForeignKey, Enum, JSON, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class VesselStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    MAINTENANCE = "maintenance"


class VoyageStatus(str, enum.Enum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TankType(str, enum.Enum):
    BALLAST = "ballast"
    FUEL = "fuel"
    CARGO = "cargo"


class SampleStatus(str, enum.Enum):
    COLLECTED = "collected"
    IN_ANALYSIS = "in_analysis"
    ANALYZED = "analyzed"
    REVIEWED = "reviewed"
    REJECTED = "rejected"


class InspectionStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class DischargeReportStatus(str, enum.Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    UNDER_REVIEW = "under_review"


class ReviewStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class Vessel(Base):
    __tablename__ = "vessels"

    id = Column(Integer, primary_key=True, index=True)
    imo_number = Column(String(20), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    flag = Column(String(50))
    gross_tonnage = Column(Float)
    deadweight = Column(Float)
    year_built = Column(Integer)
    ship_type = Column(String(50))
    status = Column(String(20), default=VesselStatus.ACTIVE.value)
    contact_info = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    remark = Column(Text)

    voyages = relationship("Voyage", back_populates="vessel")
    tanks = relationship("Tank", back_populates="vessel")


class Voyage(Base):
    __tablename__ = "voyages"

    id = Column(Integer, primary_key=True, index=True)
    vessel_id = Column(Integer, ForeignKey("vessels.id"), nullable=False)
    voyage_number = Column(String(50), nullable=False)
    departure_port = Column(String(100))
    departure_time = Column(DateTime(timezone=True))
    arrival_port = Column(String(100))
    arrival_time = Column(DateTime(timezone=True))
    status = Column(String(20), default=VoyageStatus.PLANNED.value)
    captain_name = Column(String(50))
    crew_count = Column(Integer)
    cargo_description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    remark = Column(Text)

    vessel = relationship("Vessel", back_populates="voyages")
    samples = relationship("Sample", back_populates="voyage")
    discharge_reports = relationship("DischargeReport", back_populates="voyage")


class Tank(Base):
    __tablename__ = "tanks"

    id = Column(Integer, primary_key=True, index=True)
    vessel_id = Column(Integer, ForeignKey("vessels.id"), nullable=False)
    tank_code = Column(String(50), nullable=False)
    tank_name = Column(String(100))
    tank_type = Column(String(20), default=TankType.BALLAST.value)
    capacity_cubic_meters = Column(Float, nullable=False)
    location = Column(String(100))
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    vessel = relationship("Vessel", back_populates="tanks")
    samples = relationship("Sample", back_populates="tank")


class Sample(Base):
    __tablename__ = "samples"

    id = Column(Integer, primary_key=True, index=True)
    sample_code = Column(String(50), unique=True, index=True, nullable=False)
    vessel_id = Column(Integer, ForeignKey("vessels.id"), nullable=False)
    voyage_id = Column(Integer, ForeignKey("voyages.id"), nullable=False)
    tank_id = Column(Integer, ForeignKey("tanks.id"), nullable=False)
    sampling_point = Column(String(100), nullable=False)
    sampling_time = Column(DateTime(timezone=True), nullable=False)
    sampling_timezone = Column(String(50), default="UTC")
    sampler_name = Column(String(50))
    sample_volume_liters = Column(Float)
    water_temperature = Column(Float)
    salinity = Column(Float)
    ph = Column(Float)
    turbidity = Column(Float)
    status = Column(String(20), default=SampleStatus.COLLECTED.value)
    microbe_count_estimate = Column(Integer)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    remark = Column(Text)
    sample_metadata = Column(JSON, default=dict)

    voyage = relationship("Voyage", back_populates="samples")
    tank = relationship("Tank", back_populates="samples")
    inspection_images = relationship("InspectionImage", back_populates="sample")
    inspection_tasks = relationship("InspectionTask", back_populates="sample")


class InspectionImage(Base):
    __tablename__ = "inspection_images"
    __table_args__ = (
        UniqueConstraint("sample_id", "file_hash_sha256", "capture_time", name="uq_inspection_image_sample_hash_capture"),
        Index("idx_inspection_image_sample_hash", "sample_id", "file_hash_sha256"),
    )

    id = Column(Integer, primary_key=True, index=True)
    image_key = Column(String(255), unique=True, index=True, nullable=False)
    sample_id = Column(Integer, ForeignKey("samples.id"), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_size_bytes = Column(Integer)
    content_type = Column(String(100))
    file_hash_sha256 = Column(String(64), index=True, nullable=False)
    image_width = Column(Integer)
    image_height = Column(Integer)
    magnification = Column(String(50))
    capture_device = Column(String(100))
    capture_time = Column(DateTime(timezone=True))
    uploaded_by = Column(String(50))
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())
    remark = Column(Text)

    sample = relationship("Sample", back_populates="inspection_images")
    inspection_tasks = relationship("InspectionTask", back_populates="image")


class InspectionTask(Base):
    __tablename__ = "inspection_tasks"

    id = Column(Integer, primary_key=True, index=True)
    task_code = Column(String(50), unique=True, index=True, nullable=False)
    sample_id = Column(Integer, ForeignKey("samples.id"), nullable=False)
    image_id = Column(Integer, ForeignKey("inspection_images.id"))
    status = Column(String(20), default=InspectionStatus.PENDING.value)
    microbe_count = Column(Integer, default=0)
    image_quality_score = Column(Float)
    review_status = Column(String(20), default=ReviewStatus.PENDING.value)
    reviewed_by = Column(String(50))
    reviewed_at = Column(DateTime(timezone=True))
    review_comment = Column(Text)
    detection_details = Column(JSON, default=list)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    error_message = Column(Text)
    priority = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    sample = relationship("Sample", back_populates="inspection_tasks")
    image = relationship("InspectionImage", back_populates="inspection_tasks")


class DischargeReport(Base):
    __tablename__ = "discharge_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_number = Column(String(50), unique=True, index=True, nullable=False)
    vessel_id = Column(Integer, ForeignKey("vessels.id"), nullable=False)
    voyage_id = Column(Integer, ForeignKey("voyages.id"), nullable=False)
    discharge_port = Column(String(100), nullable=False)
    discharge_port_code = Column(String(20))
    discharge_time = Column(DateTime(timezone=True))
    total_discharge_volume = Column(Float)
    status = Column(String(20), default=DischargeReportStatus.DRAFT.value)
    compliance_result = Column(Boolean)
    compliance_details = Column(JSON, default=dict)
    submitted_by = Column(String(50))
    submitted_at = Column(DateTime(timezone=True))
    approved_by = Column(String(50))
    approved_at = Column(DateTime(timezone=True))
    port_authority = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    remark = Column(Text)

    voyage = relationship("Voyage", back_populates="discharge_reports")
    report_items = relationship("DischargeReportItem", back_populates="report")


class DischargeReportItem(Base):
    __tablename__ = "discharge_report_items"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(Integer, ForeignKey("discharge_reports.id"), nullable=False)
    tank_id = Column(Integer, ForeignKey("tanks.id"))
    sample_id = Column(Integer, ForeignKey("samples.id"))
    tank_code = Column(String(50))
    discharge_volume = Column(Float)
    microbe_count = Column(Integer)
    is_compliant = Column(Boolean)
    remark = Column(Text)

    report = relationship("DischargeReport", back_populates="report_items")


class PortWhitelist(Base):
    __tablename__ = "port_whitelist"

    id = Column(Integer, primary_key=True, index=True)
    port_code = Column(String(20), unique=True, index=True, nullable=False)
    port_name = Column(String(100), nullable=False)
    country = Column(String(50))
    region = Column(String(50))
    is_active = Column(Boolean, default=True)
    max_microbe_count = Column(Integer)
    max_discharge_volume = Column(Float)
    require_pre_discharge_treatment = Column(Boolean, default=False)
    special_requirements = Column(JSON, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    remark = Column(Text)


class DischargeRule(Base):
    __tablename__ = "discharge_rules"

    id = Column(Integer, primary_key=True, index=True)
    rule_code = Column(String(50), unique=True, index=True, nullable=False)
    rule_name = Column(String(100), nullable=False)
    rule_type = Column(String(50))
    description = Column(Text)
    max_microbe_per_ml = Column(Float)
    min_sample_validity_hours = Column(Integer)
    require_ballast_exchange = Column(Boolean, default=False)
    min_exchange_depth_meters = Column(Float)
    applicable_regions = Column(JSON, default=list)
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    remark = Column(Text)


class AuditExportStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class AuditExportTask(Base):
    __tablename__ = "audit_export_tasks"
    __table_args__ = (
        Index("idx_audit_export_voyage", "voyage_id"),
        Index("idx_audit_export_status", "status"),
        Index("idx_audit_export_created", "created_at"),
    )

    id = Column(Integer, primary_key=True, index=True)
    export_code = Column(String(50), unique=True, index=True, nullable=False)
    voyage_id = Column(Integer, ForeignKey("voyages.id"), nullable=False)
    request_by = Column(String(50))
    filters = Column(JSON, default=dict)
    status = Column(String(20), default="pending", nullable=False)
    progress_percent = Column(Integer, default=0)
    total_samples = Column(Integer, default=0)
    total_images = Column(Integer, default=0)
    total_reports = Column(Integer, default=0)
    output_file_key = Column(String(255))
    output_file_size_bytes = Column(Integer)
    output_file_hash_sha256 = Column(String(64))
    error_message = Column(Text)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    voyage = relationship("Voyage")