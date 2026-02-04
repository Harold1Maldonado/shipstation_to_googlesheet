import os
import logging
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from shipstation_client import fetch_open_orders_rows
from sheets_writer import overwrite_sheet_tab_by_title


# Columns
COLUMNS = ["order status", "order date", "order #", "SKU", "QTY"]

# List of Spreadsheet IDs
# 1. Private / 2. public
SPREADSHEET_IDS = [
    "1x6P59iyBM0dSsdsxLGtaH5fJAgwa88tp7b0YBkATkr0",
    "1hP2wI3zU6TeB68JF0lu6XAF77TojW53IaeHvkxXCXcE"
]

# Tab name
TAB_NAME = "pending inv"

# Logs setup
BASE_DIR = Path(__file__).parent
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / f"pending_inv_{datetime.now().strftime('%Y-%m-%d')}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    handlers=[logging.FileHandler(
        LOG_FILE, encoding="utf-8"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)


def _require_env(name: str) -> str:
    v = os.environ.get(name)
    if not v:
        raise SystemExit(f"Missing required env var: {name}")
    return v


def main():
    load_dotenv()
    logger.info("==== Start ShipStation Open Orders -> Google Sheets ====")

    _require_env("SHIPSTATION_API_KEY")
    _require_env("SHIPSTATION_API_SECRET")
    _require_env("GOOGLE_SERVICE_ACCOUNT_JSON")

   # shipstation data fetch
    try:
        rows = fetch_open_orders_rows()
        values = [COLUMNS] + rows
        logger.info(f"Fetched {len(rows)} items from ShipStation.")
    except Exception as e:
        logger.error(f"Failed to fetch data from ShipStation: {e}")
        return

    # 2. Sheets update
    for sheet_id in SPREADSHEET_IDS:
        try:
            logger.info(f"Attempting to update spreadsheet: {sheet_id}")

            overwrite_sheet_tab_by_title(
                spreadsheet_id=sheet_id,
                tab_title=TAB_NAME,
                values=values,
                ensure_tab_exists=False,
                clear_range="A:Z",
            )

            # Confirmation log
            logger.info(
                f"CONFIRMATION: Spreadsheet '{sheet_id}' updated successfully in tab '{TAB_NAME}'.")

        except Exception as e:
            logger.error(
                f"FAILED: Could not update spreadsheet '{sheet_id}'. Error: {e}")

    logger.info("==== End ShipStation Open Orders -> Google Sheets ====")


if __name__ == "__main__":
    main()
