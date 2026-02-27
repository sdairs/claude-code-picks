"""
Configuration for LogHarvest

TODO: Add database connection settings once we pick a database
TODO: Add ingestion buffer settings
"""

from dataclasses import dataclass


@dataclass
class Config:
    # Server
    host: str = "0.0.0.0"
    port: int = 8000

    # Ingestion
    batch_size: int = 5000  # max events per batch insert
    flush_interval_seconds: int = 5  # flush buffer every N seconds
    max_buffer_size: int = 50000  # drop events if buffer exceeds this

    # Query
    max_query_results: int = 10000
    default_query_window_hours: int = 1  # default to last hour if no time range

    # Retention
    retention_days: int = 90
    cleanup_batch_size: int = 100000  # rows to delete per cleanup pass

    # TODO: Database connection settings
    # db_host: str = "localhost"
    # db_port: int = ???
    # db_name: str = "logharvest"

    # TODO: Alerting
    # alert_check_interval_seconds: int = 60


config = Config()
