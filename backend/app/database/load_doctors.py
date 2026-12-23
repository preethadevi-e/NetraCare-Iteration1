import csv
from pathlib import Path

from app.database.connection import SessionLocal
from app.models.doctor import Doctor

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CSV_FILE = PROJECT_ROOT / "data-pack-01" / "doctors.csv"

#find the doctors.csv file

def load_doctors():
    #open database session
    db = SessionLocal()
    try:
        #Open CSV File
        with open(CSV_FILE, "r", newline="",encoding="utf-8") as file:
            #Read CSV rows as dictionaries
            reader =csv.DictReader(file)

            for row in reader:
                #Create Doctor Object
                doctor = Doctor(
                    doctor_id=row["doctor_id"],
                    name=row["name"],
                    specialities=row["specialities"]
                )

                #Insert or update doctor
                db.merge(doctor)
        #save changes
        db.commit()

        print("Doctors loaded successfully!")
    except Exception as e:
        db.rollback()
        print("Error loading doctors:",e)
    finally:
        #close database session
        db.close()


if __name__ == "__main__":
    load_doctors()
