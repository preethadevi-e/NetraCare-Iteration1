from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db, require_role

from app.models.patient import Patient
from app.models.appointment import Appointment

from app.schemas.appointment_schema import AppointmentResponse, AppointmentCreate
from app.services.appointment_services import validate_patient_cancellation, reschedule_appointment


router = APIRouter(
    prefix="/patients",
    tags=["Patients"]
)


# 1. Get appointments belonging to a patient
@router.get(
    "/{patient_id}/appointments",
    response_model=list[AppointmentResponse]
)
def get_patient_appointments(
    patient_id: str,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("PATIENT"))
):
    if current_session.user_id != patient_id:
        raise HTTPException(
            status_code=403,
            detail="You cannot access another patient's appointments"
        )
    # Check whether patient exists
    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found"
        )

    # Retrieve appointments belonging to this patient
    appointments = db.query(Appointment).filter(
        Appointment.patient_id == patient_id
    ).all()

    return appointments


# 2. Cancel an appointment
@router.patch(
    "/{patient_id}/appointments/{appointment_id}/cancel",
    response_model=AppointmentResponse
)
def cancel_patient_appointment(
    patient_id: str,
    appointment_id: int,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("PATIENT"))
):
    if current_session.user_id != patient_id:
        raise HTTPException(
            status_code=403,
            detail={"reason_code": "NOT_YOUR_APPOINTMENT", "message": "You cannot access another patient's appointments"}
        )

    patient = db.query(Patient).filter(Patient.patient_id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail={"reason_code": "NOT_FOUND", "message": "Patient not found"})

    appointment = validate_patient_cancellation(patient_id, appointment_id, db)

    try:
        appointment.status = "CANCELLED"
        db.commit()
        db.refresh(appointment)
        return appointment
    except Exception:
        db.rollback()
        raise


# 3. Reschedule an appointment (cancel plus new booking)
@router.post(
    "/{patient_id}/appointments/{appointment_id}/reschedule",
    response_model=AppointmentResponse
)
def reschedule_patient_appointment(
    patient_id: str,
    appointment_id: int,
    appointment_data: AppointmentCreate,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("PATIENT"))
):
    if current_session.user_id != patient_id:
        raise HTTPException(status_code=403, detail={"reason_code": "NOT_YOUR_APPOINTMENT", "message": "You cannot access another patient's appointments"})

    if appointment_data.patient_id != patient_id:
        raise HTTPException(status_code=403, detail={"reason_code": "NOT_YOUR_APPOINTMENT", "message": "You cannot reschedule another patient's appointment"})

    try:
        return reschedule_appointment(patient_id, appointment_id, appointment_data, db)
    except Exception:
        db.rollback()
        raise
