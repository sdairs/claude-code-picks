from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

app = FastAPI(
    title="LogHarvest API",
    description="Centralized log analytics for microservices",
    version="0.1.0"
)


# --- Request Models ---

class LogEvent(BaseModel):
    timestamp: datetime
    service: str
    severity: str  # debug, info, warn, error, fatal
    message: str
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    metadata: Optional[dict] = None  # arbitrary key-value pairs


class LogBatch(BaseModel):
    events: list[LogEvent]


class AlertRule(BaseModel):
    name: str
    service: Optional[str] = None
    severity: str
    threshold: int  # trigger when count exceeds this
    window_minutes: int  # within this time window
    webhook_url: str


# --- Routes ---

@app.get("/")
async def root():
    return {"service": "LogHarvest", "version": "0.1.0"}


@app.get("/health")
async def health():
    # TODO: Check database connection
    return {"status": "healthy"}


@app.post("/ingest")
async def ingest_event(event: LogEvent):
    # TODO: Validate and store the log event
    # TODO: Buffer events and batch-insert for throughput
    # We're expecting ~50M events/day (~580/sec sustained, 100K/sec peak)
    # Single inserts won't cut it at this scale

    return {"status": "accepted", "count": 1}


@app.post("/ingest/batch")
async def ingest_batch(batch: LogBatch):
    # TODO: Store entire batch
    # This is the primary ingestion path
    # Clients buffer locally and send batches of 1000-5000 events
    # Need to handle bursts without dropping events

    return {"status": "accepted", "count": len(batch.events)}


@app.get("/query")
async def query_logs(
    service: Optional[str] = None,
    severity: Optional[str] = None,
    search: Optional[str] = None,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    limit: int = Query(default=100, le=10000),
    offset: int = 0,
):
    # TODO: Query the database with filters
    # Most queries filter by time range first, then service/severity
    # Full-text search on message field needs to be fast
    # Results always ordered by timestamp descending

    return {
        "events": [],
        "total": 0,
        "limit": limit,
        "offset": offset,
    }


@app.get("/query/aggregate")
async def query_aggregate(
    service: Optional[str] = None,
    severity: Optional[str] = None,
    start: Optional[datetime] = None,
    end: Optional[datetime] = None,
    group_by: str = Query(default="service"),  # service, severity, hour, minute
    metric: str = Query(default="count"),  # count, avg_response_ms, p95_response_ms
):
    # TODO: Run aggregation query
    # These are the bread-and-butter queries:
    # - "How many errors per service in the last hour?"
    # - "What's the p95 response time by service today?"
    # - "Show error rate over time (per minute) for last 6 hours"
    #
    # With ~50M events/day, aggregations over large time ranges
    # need to be fast. Pre-aggregation? Materialized views?
    # The data is append-only so we have options for optimization.

    return {
        "groups": [],
        "metric": metric,
        "group_by": group_by,
    }


@app.get("/services")
async def list_services():
    # TODO: Get distinct service names from the database
    # ~40 services currently, might grow to 100+

    return {"services": []}


@app.get("/alerts")
async def list_alerts():
    # TODO: Fetch alert rules from database
    return {"alerts": []}


@app.post("/alerts")
async def create_alert(rule: AlertRule):
    # TODO: Store alert rule
    # TODO: Set up periodic check against recent data

    return {
        "id": "alert_123",
        "name": rule.name,
        "status": "created",
    }


# TODO: Add these endpoints:
# - GET /query/top - Top-N queries (most errors, slowest endpoints)
# - GET /stats - Overall system stats (events/sec, storage used)
# - DELETE /alerts/{id} - Remove alert rule
# - POST /retention - Configure retention policy per service
