// Core domain types for SensorGrid

export interface Building {
  id: string;
  name: string;
  address: string;
  floors: number;
  sensorCount: number;
}

export interface Sensor {
  id: string;
  buildingId: string;
  floor: number;
  zone: string;           // e.g., "lobby", "office-3A", "server-room"
  type: SensorType;
  installedAt: Date;
  lastSeenAt?: Date;
  status: 'online' | 'offline' | 'error';
}

export type SensorType = 'temperature' | 'humidity' | 'co2' | 'occupancy' | 'power';

export interface SensorReading {
  sensorId: string;
  buildingId: string;
  floor: number;
  type: SensorType;
  value: number;
  unit: string;           // "celsius", "%", "ppm", "count", "kwh"
  timestamp: string;      // ISO 8601
}

export interface SensorBatch {
  readings: SensorReading[];
}

export interface AggregatedReading {
  sensorId?: string;       // null for building-level aggregations
  buildingId: string;
  floor?: number;
  type: SensorType;
  min: number;
  max: number;
  avg: number;
  count: number;           // number of raw readings in this bucket
  bucketStart: string;     // time bucket start
  bucketEnd: string;
}

export interface Alert {
  id: string;
  sensorId: string;
  buildingId: string;
  type: SensorType;
  condition: 'above' | 'below';
  threshold: number;
  currentValue: number;
  triggeredAt: Date;
  acknowledged: boolean;
}

// TODO: Add types for:
// - AlertRule (threshold definitions per sensor type)
// - DownsampledReading (1-min, 1-hour, 1-day rollups)
// - DashboardLayout (user's widget arrangement)
// - ExportRequest (for generating CSV/PDF reports)
