import csv
from datetime import date, datetime, time
from pathlib import Path

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import CLINIC_NOW
import app.config as config
from app.database.connection import Base
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.holiday import Holiday
from app.models.patient import Patient
from app.models.weekly_schedule import WeeklySchedule
from app.schemas.appointment_schema import AppointmentCreate
from app.services.appointment_services import (
    reschedule_appointment,
    validate_appointment_booking,
    validate_patient_cancellation,
)

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "data-pack-01"
TEST_ROWS = PACK / "stretch" / "rule_tests.csv"
SEED_ROWS = PACK / "stretch" / "appointments_seed.csv"
FIXED_NOW = datetime(2026, 11, 2, 10, 0)


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()

    for row in load_csv(PACK / "doctors.csv"):
        session.merge(Doctor(doctor_id=row["doctor_id"], name=row["name"], specialities=row["specialities"]))

    for row in load_csv(PACK / "patients.csv"):
        session.merge(Patient(patient_id=row["patient_id"], name=row["name"], mobile=row["mobile"], year_of_birth=int(row["year_of_birth"])))

    for row in load_csv(PACK / "weekly_schedule.csv"):
        session.merge(WeeklySchedule(doctor_id=row["doctor_id"], day=row["day"], session=row["session"], status=row["status"]))

    for row in load_csv(PACK / "holidays.csv"):
        session.merge(Holiday(date=datetime.strptime(row["date"], "%Y-%m-%d").date(), name=row["name"]))

    for row in load_csv(SEED_ROWS):
        session.merge(Appointment(
            appointment_id=int(row["appointment_id"].replace("A", "")),
            patient_id=row["patient_id"],
            doctor_id=row["doctor_id"],
            speciality=row["speciality"],
            appointment_date=datetime.strptime(row["date"], "%Y-%m-%d").date(),
            start_time=datetime.strptime(row["start_time"], "%H:%M").time(),
            visit_type="NEW" if row["visit_type"] == "new" else "FOLLOW_UP",
            status=row["status"].upper(),
        ))

    session.commit()
    config.CLINIC_NOW = FIXED_NOW
    yield session
    session.close()
    config.CLINIC_NOW = CLINIC_NOW


def get_reason(error):
    detail = error.detail
    if isinstance(detail, dict):
        return detail["reason_code"]
    return None


def make_booking(row):
    return AppointmentCreate(
        patient_id=row["acting_patient_id"],
        doctor_id=row["doctor_id"],
        speciality=row["speciality"],
        appointment_date=date.fromisoformat(row["date"]),
        start_time=time.fromisoformat(row["start_time"]),
        visit_type="NEW" if row["visit_type"] == "new" else "FOLLOW_UP",
    )


@pytest.mark.parametrize("row", load_csv(TEST_ROWS), ids=lambda row: row["test_id"])
def test_rule_pack(db, row):
    action = row["action"]

    if action == "book":
        try:
            result = validate_appointment_booking(make_booking(row), db)
            outcome = "allowed"
            reason = ""
        except HTTPException as error:
            outcome = "refused"
            reason = get_reason(error)

    elif action == "cancel":
        try:
            appointment_id = int(row["appointment_id"].replace("A", ""))
            if row["role"] == "staff":
                appointment = db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()
                if not appointment:
                    raise HTTPException(status_code=404, detail={"reason_code": "NOT_FOUND", "message": "Appointment not found"})
                if appointment.status != "BOOKED":
                    raise HTTPException(status_code=400, detail={"reason_code": "NOT_ACTIVE", "message": "Appointment is not active"})
                appointment.status = "CANCELLED"
                db.commit()
            else:
                validate_patient_cancellation(row["acting_patient_id"], appointment_id, db)
                appointment = db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()
                appointment.status = "CANCELLED"
                db.commit()
            outcome = "allowed"
            reason = ""
        except HTTPException as error:
            outcome = "to_staff" if get_reason(error) == "INSIDE_2_HOURS" else "refused"
            reason = get_reason(error)

    elif action == "reschedule":
        try:
            appointment_id = int(row["appointment_id"].replace("A", ""))
            reschedule_appointment(row["acting_patient_id"], appointment_id, make_booking(row), db)
            outcome = "allowed"
            reason = ""
        except HTTPException as error:
            outcome = "to_staff" if get_reason(error) == "INSIDE_2_HOURS" else "refused"
            reason = get_reason(error)

    else:
        raise AssertionError(f"Unknown action: {action}")

    assert outcome == row["expected"], f"{row['test_id']} {row['note']}: expected {row['expected']}, got {outcome}"
    assert reason == row["reason_code"], f"{row['test_id']} {row['note']}: expected reason {row['reason_code']}, got {reason}"


from types import SimpleNamespace

from app.routes.doctor_routes import complete_appointment


def test_doctor_cannot_complete_future_appointment(db):
    future = Appointment(
        appointment_id=9001,
        patient_id="P01",
        doctor_id="D1",
        speciality="Cataract",
        appointment_date=date(2026, 11, 3),
        start_time=time(9, 0),
        visit_type="NEW",
        status="BOOKED",
    )
    db.add(future)
    db.commit()

    with pytest.raises(HTTPException) as error:
        complete_appointment(
            doctor_id="D1",
            appointment_id=9001,
            db=db,
            current_session=SimpleNamespace(user_id="D1"),
        )

    assert error.value.status_code == 400
    assert "cannot be completed before" in error.value.detail


def test_doctor_cannot_complete_before_start_time(db):
    today = Appointment(
        appointment_id=9002,
        patient_id="P01",
        doctor_id="D1",
        speciality="Cataract",
        appointment_date=date(2026, 11, 2),
        start_time=time(10, 30),
        visit_type="NEW",
        status="BOOKED",
    )
    db.add(today)
    db.commit()

    with pytest.raises(HTTPException) as error:
        complete_appointment(
            doctor_id="D1",
            appointment_id=9002,
            db=db,
            current_session=SimpleNamespace(user_id="D1"),
        )

    assert error.value.status_code == 400


def test_doctor_can_complete_started_appointment(db):
    started = Appointment(
        appointment_id=9003,
        patient_id="P01",
        doctor_id="D1",
        speciality="Cataract",
        appointment_date=date(2026, 11, 2),
        start_time=time(10, 0),
        visit_type="NEW",
        status="BOOKED",
    )
    db.add(started)
    db.commit()

    result = complete_appointment(
        doctor_id="D1",
        appointment_id=9003,
        db=db,
        current_session=SimpleNamespace(user_id="D1"),
    )

    assert result.status == "COMPLETED"
