from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime

from app.database.dependencies import get_db, require_role, get_current_session
from app.config import get_clinic_now

from app.models.doctor import Doctor
from app.models.appointment import Appointment

from app.schemas.appointment_schema import AppointmentResponse


router = APIRouter(
    prefix="/doctors",
    tags=["Doctors"]
)


# 1. Get all doctors
@router.get("/")
def get_all_doctors(
    db: Session = Depends(get_db),
    current_session=Depends(get_current_session)
):

    doctors = db.query(Doctor).all()

    return doctors


# 2. Get appointments belonging to a particular doctor
@router.get("/{doctor_id}/appointments",
            response_model=list[AppointmentResponse])
def get_doctor_appointments(
    doctor_id: str,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("DOCTOR"))
):
    if current_session.user_id != doctor_id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access another doctor's appointments"
        )
    # Check whether doctor exists
    doctor = db.query(Doctor).filter(
        Doctor.doctor_id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    # Get appointments for this doctor
    appointments = db.query(Appointment).filter(
        Appointment.doctor_id == doctor_id
    ).all()

    return appointments


# 3. Mark an appointment as completed
@router.patch(
    "/{doctor_id}/appointments/{appointment_id}/complete",
    response_model=AppointmentResponse
)
def complete_appointment(
    doctor_id: str,
    appointment_id: int,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("DOCTOR"))
):
    if current_session.user_id != doctor_id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access another doctor's appointments"
        )
    # Check whether doctor exists
    doctor = db.query(Doctor).filter(
        Doctor.doctor_id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    # Find the appointment
    appointment = db.query(Appointment).filter(
        Appointment.appointment_id == appointment_id
    ).first()

    if not appointment:
        raise HTTPException(
            status_code=404,
            detail="Appointment not found"
        )

    # Make sure this appointment belongs to this doctor
    if appointment.doctor_id != doctor_id:
        raise HTTPException(
            status_code=403,
            detail="This appointment does not belong to this doctor"
        )

    # Only booked appointments can be completed
    if appointment.status != "BOOKED":
        raise HTTPException(
            status_code=400,
            detail="Only booked appointments can be completed"
        )

    # An appointment can only be completed at or after its scheduled start time
    appointment_datetime = datetime.combine(
        appointment.appointment_date,
        appointment.start_time,
    )
    clinic_now = get_clinic_now()

    if appointment_datetime > clinic_now:
        raise HTTPException(
            status_code=400,
            detail=f"Appointment cannot be completed before {appointment.appointment_date.isoformat()} {appointment.start_time.strftime('%H:%M')}"
        )

    try:
        # Change appointment status
        appointment.status = "COMPLETED"

        # Save changes in database
        db.commit()

        # Refresh appointment data
        db.refresh(appointment)

        return appointment

    except Exception:
        db.rollback()
        raise

print("Doctor router loaded")
print("Doctor routes:", router.routes)