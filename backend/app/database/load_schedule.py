import csv
from pathlib import Path

from app.database.connection import SessionLocal
from app.models.weekly_schedule import WeeklySchedule
from app.models.doctor import Doctor

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CSV_FILE = PROJECT_ROOT / "data-pack-01" / "weekly_schedule.csv"



def load_schedule():
    db = SessionLocal()

    try:
        with open(CSV_FILE, "r", newline="", encoding="utf-8") as file:

            reader = csv.DictReader(file)

            for row in reader:
                schedule = WeeklySchedule(
                    doctor_id=row["doctor_id"],
                    day=row["day"],
                    session=row["session"],
                    status=row["status"]
                )

                db.merge(schedule)

        db.commit()
        print("Weekly schedule loaded successfully!")

    except Exception as e:
        db.rollback()
        print("Error loading weekly schedule:", e)

    finally:
        db.close()


if __name__ == "__main__":
    load_schedule()
