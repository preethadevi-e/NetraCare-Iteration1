
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db, require_role
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.appointment import Appointment

router = APIRouter(
    prefix="/doctors",
    tags=["Doctor Schedule"]
)


@router.get("/{doctor_id}/schedule")
def get_doctor_schedule(
    doctor_id: str,
    appointment_date: date,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("DOCTOR"))
):
    if current_session.user_id != doctor_id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access another doctor's schedule"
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

    # Get appointments for this doctor and date
    appointments = db.query(Appointment).filter(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == appointment_date
    ).order_by(Appointment.start_time).all()

    # Prepare the schedule response
    schedule = []

    for appointment in appointments:

        patient = db.query(Patient).filter(
            Patient.patient_id == appointment.patient_id
        ).first()

        schedule.append({
            "appointment_id": appointment.appointment_id,
            "patient_id": appointment.patient_id,
            "patient_name": patient.name if patient else None,
            "speciality": appointment.speciality,
            "appointment_date": appointment.appointment_date,
            "start_time": appointment.start_time,
            "visit_type": appointment.visit_type,
            "status": appointment.status
        })

    return {
        "doctor_id": doctor.doctor_id,
        "doctor_name": doctor.name,
        "appointment_date": appointment_date,
        "total_appointments": len(schedule),
        "appointments": schedule
    }
