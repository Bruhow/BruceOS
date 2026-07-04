from datetime import datetime


def log(message: str) -> None:
    """Print a timestamped BruceOS log message."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")
