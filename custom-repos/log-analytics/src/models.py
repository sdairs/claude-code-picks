"""
Database models for LogHarvest

TODO: Pick a database that can handle our workload
Requirements:
- ~50 million inserts per day (append-only, never update)
- Fast aggregations over large time ranges
- Efficient time-range filtering (most queries specify start/end time)
- Full-text search on log messages
- Compression matters: 25 GB/day raw, need to store 90 days
- Total raw data: ~2.25 TB over retention period

Workload characteristics:
- Write-heavy but reads need to be fast too
- Data is immutable once written (no UPDATEs, no DELETEs except retention cleanup)
- Queries almost always filter by timestamp first
- Aggregations: COUNT, AVG, percentiles grouped by service/severity/time bucket
- Compression ratio is important for storage costs

For now, just defining the schema we'll need.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum


class Severity(Enum):
    DEBUG = "debug"
    INFO = "info"
    WARN = "warn"
    ERROR = "error"
    FATAL = "fatal"


@dataclass
class LogEntry:
    """A single log event. These are append-only - never updated after insert."""
    id: str
    timestamp: datetime
    service: str
    severity: Severity
    message: str
    trace_id: Optional[str]
    span_id: Optional[str]
    host: Optional[str]
    metadata: Optional[dict]  # arbitrary key-value pairs from the service


@dataclass
class ServiceInfo:
    """Cached info about known services"""
    name: str
    first_seen: datetime
    last_seen: datetime
    avg_events_per_day: int


@dataclass
class AlertRule:
    id: str
    name: str
    service: Optional[str]  # None = all services
    severity: Severity
    threshold: int
    window_minutes: int
    webhook_url: str
    created_at: datetime
    enabled: bool


@dataclass
class AlertEvent:
    """Record of a triggered alert"""
    id: str
    rule_id: str
    triggered_at: datetime
    event_count: int
    notified: bool


# TODO: Set up actual database tables/schema
# Key considerations:
# 1. Which database? Need something optimized for:
#    - High-volume append-only writes
#    - Fast aggregations over billions of rows
#    - Efficient compression (columnar storage?)
#    - Time-range partitioning
# 2. Indexing strategy for timestamp + service + severity
# 3. Retention policy: auto-delete data older than 90 days
# 4. Should we pre-aggregate common queries? (hourly rollups?)
