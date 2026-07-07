from dotenv import load_dotenv
import os
from core.sheet_repository import SheetRepository

load_dotenv()

repo = SheetRepository(
    credentials_path=os.getenv("CREDENTIALS_PATH"),
    sheet_id=os.getenv("SHEET_ID"),
    worksheet_name="IDEAS",
)

registros = repo.list_records()
print(f"Se encontraron {len(registros)} registros:")
for r in registros:
    print(r)