from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db, require_role
from app.models.appointment import Appointment
from app.schemas.appointment_schema import(AppointmentCreate, AppointmentResponse)
from app.services.appointment_services import validate_appointment_booking

router = APIRouter(
    prefix="/appointments", 
    tags =["Appointments"]
)

@router.post("/", response_model=AppointmentResponse)
def create_appointment(
    appointment_data: AppointmentCreate,
    db: Session = Depends(get_db),
    current_session=Depends(require_role("PATIENT"))
):
    try:
        if current_session.user_id != appointment_data.patient_id:
            raise HTTPException(
                status_code=403,
                detail="You can only book appointments for yourself"
            )
        # Step 1: Check all clinic booking rules
        validate_appointment_booking(appointment_data, db)

        # Step 2: Create the appointment object
        new_appointment = Appointment(
            **appointment_data.model_dump(),
            status="BOOKED"
        )

        # Step 3: Add appointment to database
        db.add(new_appointment)

        # Step 4: Save changes
        db.commit()

        # Step 5: Get the saved appointment details
        db.refresh(new_appointment)

        return new_appointment

    except Exception:
        # If anything goes wrong, undo database changes
        db.rollback()
        raise
