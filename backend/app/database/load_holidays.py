import csv
from pathlib import Path
from datetime import datetime

from app.database.connection import SessionLocal
from app.models.holiday import Holiday

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CSV_FILE = PROJECT_ROOT / "data-pack-01" / "holidays.csv"



def load_holidays():
    db = SessionLocal()

    try:
        with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:

            reader = csv.DictReader(file)

            for row in reader:
                holiday = Holiday(
                    date=datetime.strptime(
                        row["date"], "%Y-%m-%d"
                    ).date(),
                    name=row["name"]
                )

                db.merge(holiday)

        db.commit()
        print("Holidays loaded successfully!")

    except Exception as e:
        db.rollback()
        print("Error loading holidays:", e)

    finally:
        db.close()


if __name__ == "__main__":
    load_holidays()
