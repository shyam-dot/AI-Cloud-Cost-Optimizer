from pydantic import BaseModel, ConfigDict


class UsageRecordSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    timestamp: str
    cloud_provider: str
    region: str
    service: str
    resource_id: str
    resource_type: str
    instance_type: str
    cpu_utilization: float
    memory_utilization: float
    network_in: float
    network_out: float
    storage_used: float
    running_hours: float
    request_count: int
    cost: float


class DatasetSummary(BaseModel):
    total_records: int
    total_resources: int
    date_range_start: str | None
    date_range_end: str | None
    total_cost: float
    services: list[str]
    regions: list[str]
