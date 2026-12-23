import csv
from pathlib import Path
from app.database.connection import SessionLocal
from app.models.patient import Patient

PROJECT_ROOT = Path(__file__).resolve().parents[3]
CSV_FILE = PROJECT_ROOT / "data-pack-01" / "patients.csv"

#Find patients.csv

def load_patients():
    db = SessionLocal()
    try:
        with open(CSV_FILE,"r",newline="",encoding="utf-8") as file:
            reader = csv.DictReader(file)
            for row in reader:
                patient = Patient(
                    patient_id = row["patient_id"],
                    name = row["name"],
                    mobile = row["mobile"],
                    year_of_birth = int(row["year_of_birth"])
                )
                db.merge(patient)
        db.commit()
        print("Patients Loaded Successfully")
    except Exception as e:
        db.rollback()
        print("Error loading patients:",e)
    finally:
        db.close()

#"Execute the following code only when I run this Python file directly, not when another Python file imports it."
if __name__ == "__main__":
    load_patients()
