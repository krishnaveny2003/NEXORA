from pydantic import BaseModel


class DomainFactCount(BaseModel):
    source_domain: str
    fact_count: int


class DashboardOverview(BaseModel):
    pipeline_run_id: str | None
    facts_by_domain: list[DomainFactCount]
    sales: dict
    purchase: dict
    inventory: dict
    production: dict
