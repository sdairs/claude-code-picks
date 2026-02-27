// TODO: This needs authentication - redirect if not logged in

export default function Dashboard() {
  // TODO: Fetch latest readings from all sensors
  // TODO: Aggregate by building
  // TODO: Set up real-time updates (new readings every 10 seconds)

  return (
    <div>
      <h1>Dashboard</h1>

      {/* TODO: Building selector dropdown */}
      {/* TODO: Floor selector */}

      <section>
        <h2>Overview</h2>
        {/* TODO: Summary cards showing:
            - Total sensors online/offline
            - Average temperature across buildings
            - Active alerts count
            - Data points ingested today

            With 5,000 sensors reporting every 10 seconds, we're getting
            ~30M data points per hour. The dashboard needs to show
            aggregated views, not raw data points. */}
        <p>No data yet. Connect sensors to get started.</p>
      </section>

      <section>
        <h2>Sensor Readings</h2>
        {/* TODO: Time-series chart for selected building/floor
            - Needs to support zoom from 1 hour to 30 days
            - At 1-hour view: show raw data points (360 per sensor)
            - At 1-day view: show 1-minute averages
            - At 30-day view: show hourly averages
            This downsampling is critical - can't render 720M raw points */}
        <p>Select a building to view sensor data.</p>
      </section>

      <section>
        <h2>Alerts</h2>
        {/* TODO: Show recent threshold alerts */}
        <p>No active alerts.</p>
      </section>
    </div>
  );
}
