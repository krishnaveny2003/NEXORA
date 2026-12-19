import json
from collections.abc import Iterator
from datetime import datetime
from typing import TypeVar

from pydantic import BaseModel
from sqlalchemy.orm import Query

from config import get_settings

T = TypeVar("T", bound=BaseModel)


def ndjson_stream(query: Query, schema: type[T]) -> Iterator[str]:
    """Yield newline-delimited JSON records from a SQLAlchemy query."""
    batch_size = get_settings().stream_batch_size
    for row in query.yield_per(batch_size):
        payload = schema.model_validate(row).model_dump(mode="json")
        yield json.dumps(payload, default=str) + "\n"


def apply_date_range(
    query: Query,
    column,
    start_date: datetime | None,
    end_date: datetime | None,
) -> Query:
    """Filter a query by optional inclusive start/end on a datetime column."""
    if start_date is not None:
        query = query.filter(column >= start_date)
    if end_date is not None:
        query = query.filter(column <= end_date)
    return query
