from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database.dependencies import get_db, require_role

from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.appointment import Appointment

from app.schemas.appointment_schema import (
    AppointmentCreate,
    AppointmentResponse
)

from app.services.appointment_services import validate_appointment_booking


router = APIRouter(
    prefix="/staff",
    tags=["Staff"]
)


# 1. View all appointments
@router.get(
    "/appointments",
    response_model=list[AppointmentResponse]
)
def get_all_appointments(
    appointment_date: date | None = None,
    doctor_id: str | None = None,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("STAFF"))
):
    query = db.query(Appointment)

    if appointment_date:
        query = query.filter(Appointment.appointment_date == appointment_date)
    if doctor_id:
        query = query.filter(Appointment.doctor_id == doctor_id)

    appointments = query.order_by(
        Appointment.appointment_date,
        Appointment.start_time
    ).all()

    result = []
    for appointment in appointments:
        patient = db.query(Patient).filter(
            Patient.patient_id == appointment.patient_id
        ).first()
        doctor = db.query(Doctor).filter(
            Doctor.doctor_id == appointment.doctor_id
        ).first()

        result.append({
            "appointment_id": appointment.appointment_id,
            "patient_id": appointment.patient_id,
            "patient_name": patient.name if patient else None,
            "doctor_id": appointment.doctor_id,
            "doctor_name": doctor.name if doctor else None,
            "speciality": appointment.speciality,
            "appointment_date": appointment.appointment_date,
            "start_time": appointment.start_time,
            "visit_type": appointment.visit_type,
            "status": appointment.status,
        })

    return result


# 2. Staff books an appointment for a patient
@router.post(
    "/appointments",
    response_model=AppointmentResponse
)
def staff_book_appointment(
    appointment_data: AppointmentCreate,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("STAFF"))
):

    try:
        # Apply the same clinic booking rules
        validate_appointment_booking(appointment_data, db)

        # Create appointment
        new_appointment = Appointment(
            **appointment_data.model_dump(),
            status="BOOKED"
        )

        db.add(new_appointment)
        db.commit()
        db.refresh(new_appointment)

        return new_appointment

    except Exception:
        db.rollback()
        raise


# 3. Staff cancels any appointment
@router.patch(
    "/appointments/{appointment_id}/cancel",
    response_model=AppointmentResponse
)
def staff_cancel_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("STAFF"))
):

    # Find appointment
    appointment = db.query(Appointment).filter(
        Appointment.appointment_id == appointment_id
    ).first()

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    # Only booked appointments can be cancelled
    if appointment.status != "BOOKED":
        raise HTTPException(
            status_code=400,
            detail="Only booked appointments can be cancelled"
        )

    try:
        # Staff can cancel at any time
        appointment.status = "CANCELLED"

        db.commit()
        db.refresh(appointment)

        return appointment

    except Exception:
        db.rollback()
        raise


# 4. Staff registers a walk-in patient
class StaffPatientCreate(BaseModel):
    name: str
    mobile: str
    year_of_birth: int = 2000


@router.post("/patients", response_model=dict)
def staff_register_patient(
    patient_data: StaffPatientCreate,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("STAFF"))
):
    if not patient_data.name.strip():
        raise HTTPException(status_code=400, detail="Patient name is required")

    patient = db.query(Patient).filter(Patient.mobile == patient_data.mobile.strip()).first()

    if patient:
        if patient.name.strip().lower() != patient_data.name.strip().lower():
            raise HTTPException(status_code=400, detail="The mobile number belongs to a different patient")
    else:
        patient_ids = db.query(Patient.patient_id).all()
        numbers = [
            int(patient_id[1:])
            for (patient_id,) in patient_ids
            if patient_id.startswith("P") and patient_id[1:].isdigit()
        ]
        next_number = max(numbers, default=0) + 1
        patient = Patient(
            patient_id=f"P{next_number:02d}",
            name=patient_data.name.strip(),
            mobile=patient_data.mobile.strip(),
            year_of_birth=patient_data.year_of_birth,
        )
        db.add(patient)
        db.commit()
        db.refresh(patient)

    return {
        "patient_id": patient.patient_id,
        "name": patient.name,
        "mobile": patient.mobile,
    }