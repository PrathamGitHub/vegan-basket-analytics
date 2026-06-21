"""Google Sheets API client for Vegan Basket operational worksheets."""

from __future__ import annotations

from typing import Protocol

from google.oauth2 import service_account
from googleapiclient.discovery import Resource, build

from pipelines.config import Settings

SHEETS_READONLY_SCOPE = "https://www.googleapis.com/auth/spreadsheets.readonly"


class SheetsClient(Protocol):
    """Protocol for reading worksheet values."""

    def read_tab(self, *, sheet_tab: str) -> list[list[str]]:
        """Return all rows for a worksheet tab, including the header row."""


class GoogleSheetsClient:
    """Read-only Google Sheets API v4 client using a service account."""

    def __init__(self, *, settings: Settings, service: Resource | None = None) -> None:
        self._settings = settings
        self._service = service or self._build_service(settings)

    @staticmethod
    def _build_service(settings: Settings) -> Resource:
        credentials_path = settings.google_service_account_file
        if not credentials_path.exists() or credentials_path.stat().st_size == 0:
            msg = f"Missing or empty credentials file: {credentials_path}"
            raise FileNotFoundError(msg)
        credentials = service_account.Credentials.from_service_account_file(
            str(credentials_path),
            scopes=[SHEETS_READONLY_SCOPE],
        )
        return build("sheets", "v4", credentials=credentials, cache_discovery=False)

    def read_tab(self, *, sheet_tab: str) -> list[list[str]]:
        result = (
            self._service.spreadsheets()
            .values()
            .get(
                spreadsheetId=self._settings.google_sheet_id,
                range=f"'{sheet_tab}'",
            )
            .execute()
        )
        return result.get("values", [])


class InMemorySheetsClient:
    """In-memory sheet reader for unit tests."""

    def __init__(self, tabs: dict[str, list[list[str]]]) -> None:
        self._tabs = tabs

    def read_tab(self, *, sheet_tab: str) -> list[list[str]]:
        if sheet_tab not in self._tabs:
            msg = f"Unknown worksheet tab: {sheet_tab!r}"
            raise KeyError(msg)
        return self._tabs[sheet_tab]
