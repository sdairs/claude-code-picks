# LogHarvest - Centralized Log Analytics

A centralized log analytics platform for a microservices architecture. We have ~40 services generating logs and need one place to search, aggregate, and alert on them.

## Current Status
- Basic FastAPI structure
- No database yet (nothing stored)
- No ingestion pipeline
- No query engine

## Scale
- ~50 million log events per day (~25 GB/day raw)
- Peak bursts of 100K events/second during deployments
- Need to retain 90 days of logs
- Query response time target: < 2 seconds for most aggregations

## Planned Features
- Log ingestion API (structured JSON logs)
- Time-range queries ("show me errors from last 2 hours")
- Aggregation dashboards (error rates, latency percentiles, throughput)
- Full-text search across log messages
- Alerting rules (trigger on error rate spikes)
- Per-service and per-severity breakdowns
- Log retention and automatic cleanup

## Query Patterns
- Filter by time range, service name, severity level
- Count events grouped by service, severity, or status code
- Percentile calculations (p50, p95, p99 response times)
- Full-text search in log messages
- Top-N queries (which endpoints have most errors?)
- Rarely update or delete - logs are append-only

## Tech Stack
- Python 3.12
- FastAPI
- Uvicorn

## Running

```bash
pip install -e .
uvicorn src.main:app --reload
```

## API Endpoints (Planned)

```
POST /ingest           - Receive log events (single or batch)
POST /ingest/batch     - Receive large batches of log events
GET  /query            - Query logs with filters
GET  /query/aggregate  - Run aggregation queries
GET  /services         - List known services
GET  /alerts           - List alert rules
POST /alerts           - Create alert rule
```

## TODO
- [ ] Pick a database (need to handle ~50M inserts/day, fast aggregations)
- [ ] Set up ingestion pipeline (buffering, batch inserts)
- [ ] Build query API for time-range searches
- [ ] Add full-text search for log messages
- [ ] Add alerting engine
- [ ] Set up data retention/cleanup (auto-delete after 90 days)
- [ ] Add authentication for API access
- [ ] Deploy somewhere
