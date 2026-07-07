"""
Capa core: logica pura de acceso a la hoja de Google Sheets.

Esta clase NO sabe nada de MCP. Se puede probar, importar y usar
desde cualquier otro contexto (un script, un CLI, una API REST).
Esa independencia es lo que la hace reutilizable entre proyectos.
"""

import uuid
from typing import Any

import gspread
from google.oauth2.service_account import Credentials


SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


class SheetRepository:
    def __init__(
        self,
        credentials_path: str,
        sheet_id: str,
        worksheet_name: str,
        id_column: str = "id",
    ):
        self.id_column = id_column
        self.worksheet = self._connect(credentials_path, sheet_id, worksheet_name)

    def _connect(self, credentials_path: str, sheet_id: str, worksheet_name: str):
        creds = Credentials.from_service_account_file(credentials_path, scopes=SCOPES)
        client = gspread.authorize(creds)
        spreadsheet = client.open_by_key(sheet_id)
        return spreadsheet.worksheet(worksheet_name)

    def list_records(self, filters: dict[str, Any] | None = None) -> list[dict]:
        self._ensure_ids()
        records = self.worksheet.get_all_records()

        if not filters:
            return records

        return [
            r for r in records
            if all(str(r.get(k, "")).strip().lower() == str(v).strip().lower()
                   for k, v in filters.items())
        ]

    def get_record(self, record_id: str) -> dict | None:
        for record in self.list_records():
            if record.get(self.id_column) == record_id:
                return record
        return None

    def search(self, query: str) -> list[dict]:
        query_lower = query.strip().lower()
        return [
            r for r in self.list_records()
            if any(query_lower in str(value).lower() for value in r.values())
        ]

    def create_record(self, data: dict[str, Any]) -> dict:
        headers = self.worksheet.row_values(1)
        new_id = str(uuid.uuid4())
        data = {**data, self.id_column: new_id}

        row = [str(data.get(header, "")) for header in headers]
        self.worksheet.append_row(row)
        return data

    def update_record(self, record_id: str, data: dict[str, Any]) -> dict | None:
        row_index = self._find_row_index(record_id)
        if row_index is None:
            return None

        headers = self.worksheet.row_values(1)
        for column_name, value in data.items():
            if column_name not in headers:
                continue
            col_index = headers.index(column_name) + 1
            self.worksheet.update_cell(row_index, col_index, str(value))

        return self.get_record(record_id)

    def delete_record(self, record_id: str) -> bool:
        row_index = self._find_row_index(record_id)
        if row_index is None:
            return False
        self.worksheet.delete_rows(row_index)
        return True

    def _find_row_index(self, record_id: str) -> int | None:
        try:
            cell = self.worksheet.find(record_id)
            return cell.row
        except gspread.exceptions.CellNotFound:
            return None

    def _ensure_ids(self) -> None:
        headers = self.worksheet.row_values(1)
        if self.id_column not in headers:
            raise ValueError(
                f"No existe la columna '{self.id_column}' en la hoja. "
                "Agregala manualmente antes de continuar."
            )

        id_col_index = headers.index(self.id_column) + 1
        records = self.worksheet.get_all_records()

        for offset, record in enumerate(records):
            if str(record.get(self.id_column, "")).strip() == "":
                row_number = offset + 2
                self.worksheet.update_cell(row_number, id_col_index, str(uuid.uuid4()))