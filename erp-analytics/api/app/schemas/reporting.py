from pydantic import BaseModel, Field


class ReportMeta(BaseModel):
    pipeline_run_id: str | None
    has_data: bool
    message: str | None = Field(
        default=None,
        description="Set when has_data is false; explains how to load analytics.",
    )


class TimeSeriesPoint(BaseModel):
    period: str = Field(description="Bucket start date (ISO YYYY-MM-DD).")
    value: float = Field(description="Primary metric (revenue, spend, quantity, etc.).")
    count: int = Field(default=0, description="Row or event count in the bucket.")


class TimeSeriesReport(ReportMeta):
    granularity: str
    points: list[TimeSeriesPoint]


class CategoryChartPoint(BaseModel):
    label: str
    value: float
    count: int | None = None


class CategoryChartReport(ReportMeta):
    points: list[CategoryChartPoint]


class MultiSeriesPoint(BaseModel):
    period: str
    value: float


class ChartSeries(BaseModel):
    name: str
    points: list[MultiSeriesPoint]


class MultiSeriesReport(ReportMeta):
    granularity: str
    series: list[ChartSeries]


class DashboardTrendPoint(BaseModel):
    period: str
    sales_revenue: float
    purchase_spend: float
    sale_count: int
    purchase_count: int


class DashboardTrendReport(ReportMeta):
    granularity: str
    points: list[DashboardTrendPoint]
