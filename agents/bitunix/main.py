from datetime import datetime


def log(message: str) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {message}")


def main() -> None:
    log("BruceOS - Bitunix Agent starting")
    log("Status: ready")


if __name__ == "__main__":
    main()
