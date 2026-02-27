import express from 'express';
import { ingestRouter } from './routes/ingest.js';
import { queryRouter } from './routes/query.js';

const app = express();
app.use(express.json({ limit: '10mb' }));  // large batches

// --- Routes ---

app.get('/', (_req, res) => {
  res.json({ service: 'EventPulse', version: '0.1.0' });
});

app.get('/health', (_req, res) => {
  // TODO: Check database connection
  res.json({ status: 'healthy' });
});

app.use('/track', ingestRouter);
app.use('/query', queryRouter);

// TODO: Add routes:
// - GET /events - list raw events with filters
// - GET /properties - list known event/user properties
// - POST /auth - authentication endpoints

const port = process.env.PORT || 3000;
app.listen(port, () => {
  console.log(`EventPulse listening on port ${port}`);
});
