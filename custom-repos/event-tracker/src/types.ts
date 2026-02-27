// Core types for EventPulse

export interface TrackEvent {
  event: string;            // event name, e.g. "page_view", "signup", "purchase"
  userId?: string;          // identified user
  anonymousId?: string;     // pre-identification anonymous ID
  timestamp: string;        // ISO 8601
  properties?: Record<string, string | number | boolean>;
  // High cardinality fields: userId, page URL, referrer, campaign, etc.
  // Can have hundreds of unique property keys across all events
}

export interface TrackBatch {
  events: TrackEvent[];
}

export interface FunnelStep {
  event: string;
  filters?: Record<string, string | number>;
}

export interface FunnelQuery {
  steps: FunnelStep[];      // ordered list of events user must complete
  startDate: string;
  endDate: string;
  windowDays: number;       // max days between first and last step
}

export interface FunnelResult {
  steps: {
    event: string;
    count: number;          // users who reached this step
    dropoff: number;        // users who didn't continue
    conversionRate: number; // percentage from step 1
  }[];
  totalStarted: number;
  totalCompleted: number;
}

export interface RetentionQuery {
  cohortEvent: string;      // event that defines the cohort (e.g., "signup")
  returnEvent: string;      // event that counts as "returned" (e.g., "login")
  startDate: string;
  endDate: string;
  granularity: 'day' | 'week' | 'month';
}

export interface RetentionResult {
  cohorts: {
    period: string;         // cohort period label
    size: number;           // users in cohort
    retention: number[];    // percentage retained in each subsequent period
  }[];
}

export interface CountQuery {
  event?: string;
  startDate: string;
  endDate: string;
  groupBy?: string;         // property to group by
  metric: 'total' | 'unique_users';
}

export interface TimeseriesQuery {
  event?: string;
  startDate: string;
  endDate: string;
  granularity: 'minute' | 'hour' | 'day' | 'week' | 'month';
  metric: 'total' | 'unique_users';
}

// TODO: Add types for:
// - UserSegment (filter users by properties)
// - SavedQuery (persist query definitions)
// - Dashboard (collection of saved queries)
