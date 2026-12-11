from pydantic import BaseModel


class CostTrendPoint(BaseModel):
    period: str
    cost: float
    record_count: int


class CostBreakdownItem(BaseModel):
    name: str
    cost: float
    percentage: float
    record_count: int


class TopResourceItem(BaseModel):
    resource_id: str
    service: str
    region: str
    resource_type: str
    instance_type: str
    total_cost: float
    avg_cpu_utilization: float
    avg_memory_utilization: float
    record_count: int


class UploadResult(BaseModel):
    filename: str
    mode: str
    rows_ingested: int
    total_records_after: int
