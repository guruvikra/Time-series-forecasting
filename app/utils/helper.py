from datetime import datetime, timedelta

def calculate_end_time(start_time: str, interval_seconds: int, context_length: int) -> str:
    """
    Calculate end time as string formatted 'YYYY-MM-DD HH:MM:SS' for ClickHouse query.

    Args:
        start_time (str): ISO 8601 datetime string like '2025-08-01T00:00:00Z'.
        interval_seconds (int): Interval duration in seconds.
        context_length (int): Number of intervals.

    Returns:
        str: End time formatted as 'YYYY-MM-DD HH:MM:SS'.
    """
    start = datetime.fromisoformat(start_time.replace("Z", "+00:00"))
    total_seconds = interval_seconds * context_length
    end = start + timedelta(seconds=total_seconds)
    return end.strftime('%Y-%m-%d %H:%M:%S')
