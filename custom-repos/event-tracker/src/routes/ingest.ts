import { Router } from 'express';
import type { TrackEvent, TrackBatch } from '../types.js';

export const ingestRouter = Router();

// In-memory buffer - this is temporary until we set up proper storage
// TODO: Replace with actual database writes
const buffer: TrackEvent[] = [];

ingestRouter.post('/', (req, res) => {
  const event: TrackEvent = req.body;

  // TODO: Validate event shape
  // TODO: Add server timestamp if not provided
  // TODO: Store to database
  //
  // At ~7M events/day, we need to batch these inserts.
  // Single-row inserts will be way too slow.

  buffer.push(event);
  res.json({ status: 'accepted', count: 1 });
});


ingestRouter.post('/batch', (req, res) => {
  const batch: TrackBatch = req.body;

  // TODO: Validate batch
  // TODO: Buffer and batch-insert to database
  //
  // This is the main ingestion path for SDKs.
  // Client SDKs buffer events locally and send batches of 50-500.
  // At peak (product launches, campaigns), we see bursts of 10K+ events/second.
  // The database needs to handle high-volume appends without blocking reads.

  buffer.push(...batch.events);
  res.json({ status: 'accepted', count: batch.events.length });
});


// TODO: Implement buffer flushing
// - Flush to database every N seconds or when buffer hits M events
// - Need to handle flush failures gracefully (don't lose events)
// - Consider a write-ahead log or message queue for durability?
