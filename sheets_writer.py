import os
from typing import Any, List
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def _sheets_service():
    json_path = os.environ["GOOGLE_SERVICE_ACCOUNT_JSON"]
    creds = Credentials.from_service_account_file(json_path, scopes=SCOPES)
    return build("sheets", "v4", credentials=creds, cache_discovery=False)


def overwrite_sheet_tab_by_title(
    spreadsheet_id: str,
    tab_title: str,
    values: List[List[Any]],
    ensure_tab_exists: bool = False,
    clear_range: str = "A:Z",
) -> None:
    service = _sheets_service()

    range_to_clear = f"'{tab_title}'!{clear_range}"
    range_to_update = f"'{tab_title}'!A1"

    service.spreadsheets().values().clear(
        spreadsheetId=spreadsheet_id,
        range=range_to_clear,
        body={},
    ).execute()

    service.spreadsheets().values().update(
        spreadsheetId=spreadsheet_id,
        range=range_to_update,
        valueInputOption="RAW",
        body={"values": values},
    ).execute()
