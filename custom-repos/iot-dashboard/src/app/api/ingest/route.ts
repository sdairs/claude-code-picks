import { NextResponse } from 'next/server'
import type { SensorReading, SensorBatch } from '@/lib/types'

// TODO: Add database connection
// TODO: Add ingestion buffer

export async function POST(request: Request) {
  const body = await request.json()

  // Handle single reading or batch
  if (Array.isArray(body.readings)) {
    // Batch ingestion - this is the primary path
    // Sensors send batches of 6 readings (1 minute of data at 10s intervals)
    // With 5,000 sensors, that's ~5,000 batch requests per minute
    // Each batch = 6 rows, so ~30,000 inserts per minute = 500/sec sustained
    //
    // TODO: Buffer these and batch-insert to database
    // TODO: Single-row inserts will be way too slow at this volume

    const batch: SensorBatch = body
    return NextResponse.json({
      status: 'accepted',
      count: batch.readings.length,
    })
  }

  // Single reading
  const reading: SensorReading = body
  return NextResponse.json({
    status: 'accepted',
    count: 1,
  })
}
