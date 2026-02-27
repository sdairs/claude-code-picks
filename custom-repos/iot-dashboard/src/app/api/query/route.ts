import { NextResponse } from 'next/server'

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url)

  const sensorId = searchParams.get('sensorId')
  const buildingId = searchParams.get('buildingId')
  const floorId = searchParams.get('floorId')
  const metric = searchParams.get('metric') || 'temperature'
  const start = searchParams.get('start')
  const end = searchParams.get('end')
  const granularity = searchParams.get('granularity') || 'raw'

  // TODO: Query database based on params
  //
  // Query patterns:
  // 1. Latest reading per sensor (for live dashboard tiles)
  //    - Get most recent row for each sensor in a building
  //    - ~100 sensors per building, need this fast for real-time view
  //
  // 2. Time-series for single sensor
  //    - All readings for sensor X between start and end
  //    - At raw granularity: 360 readings per hour per sensor
  //    - For 24 hours: 8,640 data points (fine to return raw)
  //    - For 30 days: 259,200 data points (need downsampling)
  //
  // 3. Building-level aggregations
  //    - AVG(temperature), MAX(co2), SUM(power) across all sensors on a floor
  //    - Grouped by time bucket (1 min, 1 hour, 1 day)
  //    - Involves scanning all sensors for that building
  //
  // 4. Downsampled views
  //    - Pre-computed 1-minute, 1-hour, 1-day rollups
  //    - MIN, MAX, AVG per sensor per time bucket
  //    - Critical for dashboard performance at longer time ranges
  //
  // With 720M data points per day, raw queries over multiple days
  // need to be very efficient. The database needs to handle:
  // - Columnar scans for aggregation
  // - Efficient time-range filtering
  // - Good compression (lots of repeated sensor IDs, building IDs)

  return NextResponse.json({
    data: [],
    sensorId,
    buildingId,
    metric,
    granularity,
  })
}
