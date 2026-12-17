import argparse
import logging
from pathlib import Path

from dotenv import load_dotenv

from config import INPUT_DIR, OUTPUT_DIR, LOG_DIR
from src.pipeline import process_client
from src.emailer import email_client_package


def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_DIR / "processing.log", encoding="utf-8"),
            logging.StreamHandler()
        ],
        force=True,
    )


def main():
    load_dotenv()
    setup_logging()

    parser = argparse.ArgumentParser(description="Monthly and annual business reporting automation")
    parser.add_argument("--client", help="Process only this client folder name")
    parser.add_argument("--send-email", action="store_true", help="Email the generated ZIP package")
    args = parser.parse_args()

    if not INPUT_DIR.exists():
        raise SystemExit(f"Input directory not found: {INPUT_DIR}")

    client_dirs = [p for p in INPUT_DIR.iterdir() if p.is_dir()]
    if args.client:
        client_dirs = [p for p in client_dirs if p.name == args.client]
        if not client_dirs:
            raise SystemExit(f"Client folder not found: {args.client}")

    if not client_dirs:
        raise SystemExit("No client folders found inside input/.")

    for client_dir in sorted(client_dirs):
        try:
            package_path, client_config = process_client(client_dir, OUTPUT_DIR)
            logging.info("Completed client %s: %s", client_dir.name, package_path)

            if args.send_email:
                email_client_package(package_path, client_config)
        except Exception:
            logging.exception("Failed processing client %s", client_dir.name)


if __name__ == "__main__":
    main()