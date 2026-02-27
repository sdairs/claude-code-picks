# EventPulse - Self-Hosted Product Analytics

A self-hosted alternative to Mixpanel/Amplitude for tracking user behavior. We want to own our data and not pay per-event pricing at our scale.

## Current Status
- Basic Express/TypeScript structure
- No database yet (nothing stored)
- No ingestion pipeline
- No query engine

## Scale
- ~200 million events per month (~7M/day)
- ~50,000 monthly active users generating events
- Events are immutable after capture (never updated)
- Need to retain 12 months of data for year-over-year comparisons

## Planned Features
- Event ingestion API (track page views, clicks, custom events)
- Funnel analysis (did users complete signup -> onboard -> purchase?)
- Retention cohorts (what % of users from week X came back in week X+1?)
- Real-time event counts (live dashboard showing events/minute)
- User segmentation by properties
- Export raw events for ad-hoc analysis

## Query Patterns
- Funnel queries: ordered sequence of events per user within a time window
- Retention: group users by signup week, check if they fired events in subsequent weeks
- Counts/uniques grouped by event name, time bucket, user properties
- High cardinality dimensions (user_id, page_url, referrer)
- Time-range filtering on every query
- Never update events after write

## Tech Stack
- Node.js 20
- TypeScript
- Express

## Running

```bash
npm install
npm run dev
```

## API Endpoints (Planned)

```
POST /track            - Track a single event
POST /track/batch      - Track a batch of events
GET  /query/funnel     - Funnel analysis
GET  /query/retention  - Retention cohort analysis
GET  /query/count      - Event counts and uniques
GET  /query/timeseries - Counts over time buckets
GET  /events           - List raw events (with filters)
GET  /properties       - List known event properties
```

## TODO
- [ ] Pick a database (need fast writes + fast aggregations over 200M+ events)
- [ ] Build ingestion pipeline with buffering
- [ ] Implement funnel query engine
- [ ] Implement retention cohort queries
- [ ] Add real-time event counting
- [ ] Build user segmentation
- [ ] Add authentication
- [ ] Deploy somewhere
