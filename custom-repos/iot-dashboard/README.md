# SensorGrid - IoT Sensor Monitoring Dashboard

A real-time monitoring dashboard for IoT sensor networks. Built for a facilities management company that monitors sensors across office buildings.

## Current Status
- Basic Next.js 14 app structure
- No database yet (nothing stored)
- No ingestion pipeline
- No dashboard charts

## Scale
- 5,000 sensors across 50 buildings
- Each sensor reports every 10 seconds
- ~30 million data points per hour (~720M/day)
- Need to retain raw data for 30 days, downsampled data for 1 year

## Sensor Types
- Temperature (Celsius, 1 decimal)
- Humidity (%, 1 decimal)
- CO2 (ppm, integer)
- Occupancy (count, integer)
- Power consumption (kWh, 2 decimals)

## Planned Features
- Sensor data ingestion API
- Real-time dashboard with live readings
- Historical charts (zoom from 1 hour to 30 days)
- Building-level and floor-level aggregations
- Alerting when sensors exceed thresholds
- Automatic downsampling (raw -> 1min -> 1hr -> 1day)
- Export data for reports

## Query Patterns
- Latest reading per sensor (for live dashboard)
- Time-series for a single sensor (zoom in/out on chart)
- Aggregation across sensors in a building or floor
- Min/max/avg per time bucket for downsampled views
- Anomaly detection (readings outside normal range)
- Data is append-only, never updated after write

## Tech Stack
- Next.js 14 (App Router)
- TypeScript
- React 18

## Getting Started

```bash
npm install
npm run dev
```

## TODO
- [ ] Pick a database (need to handle 30M inserts/hour, fast time-series queries)
- [ ] Build ingestion API for sensor data
- [ ] Create real-time dashboard with charts
- [ ] Add building/floor aggregation views
- [ ] Implement automatic downsampling
- [ ] Add alerting for threshold breaches
- [ ] Add authentication
- [ ] Deploy somewhere
