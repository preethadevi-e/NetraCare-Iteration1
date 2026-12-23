from datetime import date, datetime, time, timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database.dependencies import get_db, require_role
from app.config import get_clinic_now

from app.models.doctor import Doctor
from app.models.weekly_schedule import WeeklySchedule
from app.models.appointment import Appointment

from app.services.appointment_services import (
    validate_appointment_date,
    validate_clinic_open_date
)


router = APIRouter(
    tags=["Availability"]
)


# Get available appointment slots
@router.get("/slots")
def get_available_slots(
    doctor_id: str,
    appointment_date: date,
    visit_type: Literal["NEW", "FOLLOW_UP"],
    db: Session = Depends(get_db),
    current_session=Depends(require_role("PATIENT", "STAFF"))
):

    # Step 1: Check whether doctor exists
    doctor = db.query(Doctor).filter(
        Doctor.doctor_id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    # Step 2: Validate appointment date
    validate_appointment_date(appointment_date)

    # Step 3: Check whether clinic is open
    validate_clinic_open_date(appointment_date, db)

    # Step 4: Decide consultation duration
    if visit_type == "NEW":
        duration = timedelta(minutes=20)
    else:
        duration = timedelta(minutes=10)

    # Step 5: Get the weekday abbreviation
    day = appointment_date.strftime("%a")

    # Step 6: Define clinic sessions
    sessions = [
        ("AM", time(9, 0), time(13, 0)),
        ("PM", time(14, 0), time(18, 0))
    ]

    # Step 7: Get existing booked appointments
    existing_appointments = db.query(Appointment).filter(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == appointment_date,
        Appointment.status == "BOOKED"
    ).all()

    # Step 8: Prepare available slots
    available_slots = []
    schedule_statuses = []

    current_datetime = get_clinic_now()

    # Step 9: Check each clinic session
    for session_name, session_start, session_end in sessions:

        # Find doctor's schedule for this day and session
        schedule = db.query(WeeklySchedule).filter(
            WeeklySchedule.doctor_id == doctor_id,
            WeeklySchedule.day == day,
            WeeklySchedule.session == session_name
        ).first()

        schedule_statuses.append(schedule.status if schedule else "OFF")

        # Only OPD sessions can offer appointment slots
        if not schedule or schedule.status != "OPD":
            continue

        # Convert session timings into datetime
        session_start_datetime = datetime.combine(
            appointment_date,
            session_start
        )

        session_end_datetime = datetime.combine(
            appointment_date,
            session_end
        )

        # First possible appointment time
        slot_start = session_start_datetime

        # Step 10: Generate slots at 10-minute intervals
        while slot_start + duration <= session_end_datetime:

            slot_end = slot_start + duration

            # Skip past appointment times for today's date
            if (
                appointment_date == current_datetime.date()
                and slot_start <= current_datetime
            ):
                slot_start += timedelta(minutes=10)
                continue

            # Step 11: Check whether this slot overlaps
            # with an existing booked appointment
            is_booked = False

            for existing in existing_appointments:

                existing_start = datetime.combine(
                    appointment_date,
                    existing.start_time
                )

                if existing.visit_type == "NEW":
                    existing_duration = timedelta(minutes=20)
                else:
                    existing_duration = timedelta(minutes=10)

                existing_end = existing_start + existing_duration

                if (
                    slot_start < existing_end
                    and slot_end > existing_start
                ):
                    is_booked = True
                    break

            # Step 12: Add free slot to the result
            if not is_booked:
                available_slots.append({
                    "session": session_name,
                    "start_time": slot_start.strftime("%H:%M:%S")
                })

            # Move to the next 10-minute interval
            slot_start += timedelta(minutes=10)

    unavailable_reason = None
    am_status = schedule_statuses[0] if len(schedule_statuses) > 0 else "OFF"
    pm_status = schedule_statuses[1] if len(schedule_statuses) > 1 else "OFF"

    weekday_name = appointment_date.strftime('%A')

    if am_status == "SURGERY" and pm_status != "SURGERY":
        unavailable_reason = f"{doctor.name} is in surgery {weekday_name} morning"
    elif pm_status == "SURGERY" and am_status != "SURGERY":
        unavailable_reason = f"{doctor.name} is in surgery {weekday_name} afternoon"
    elif am_status == "SURGERY" and pm_status == "SURGERY":
        unavailable_reason = f"{doctor.name} is in surgery all day {weekday_name}"
    elif am_status == "OFF" and pm_status == "OFF":
        unavailable_reason = f"{doctor.name} is not at the clinic on {weekday_name}s"
    elif not available_slots:
        unavailable_reason = "No available slots for this doctor and visit type"

    # Step 13: Return available slots
    return {
        "doctor_id": doctor_id,
        "doctor_name": doctor.name,
        "appointment_date": appointment_date,
        "visit_type": visit_type,
        "duration_minutes": int(duration.total_seconds() / 60),
        "available_slots": available_slots,
        "unavailable_reason": unavailable_reason
    }
