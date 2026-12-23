from datetime import date, timedelta, time, datetime

from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.holiday import Holiday
from app.models.weekly_schedule import WeeklySchedule
from app.models.doctor import Doctor
from app.models.appointment import Appointment
from app.models.patient import Patient
from app.schemas.appointment_schema import AppointmentCreate
from app.config import get_clinic_now
from app.services.clinic_errors import clinic_error


# --------------------------------------------------
# CLINIC TIME SETTINGS
# --------------------------------------------------

AM_SESSION_START = time(9, 0)
AM_SESSION_END = time(13, 0)

PM_SESSION_START = time(14, 0)
PM_SESSION_END = time(18, 0)


# --------------------------------------------------
# RULE 1: VALIDATE APPOINTMENT DATE
# --------------------------------------------------

def validate_appointment_date(appointment_date: date):

    clinic_now = get_clinic_now()
    today = clinic_now.date()

    if appointment_date < today:
        clinic_error(400, "IN_PAST", "Cannot book an appointment for a past date")

    maximum_date = today + timedelta(days=30)

    if appointment_date > maximum_date:
        clinic_error(400, "BEYOND_30_DAYS", "Appointments can only be booked within the next 30 days")


# --------------------------------------------------
# RULE 2: CHECK WHETHER THE CLINIC IS OPEN
# --------------------------------------------------

def validate_clinic_open_date(
    appointment_date: date,
    db: Session
):

    # Sunday check: weekday() returns 6 for Sunday
    if appointment_date.weekday() == 6:
        clinic_error(400, "CLINIC_CLOSED", "Clinic is closed on Sundays")

    # Check whether the date is a holiday
    holiday = db.query(Holiday).filter(
        Holiday.date == appointment_date
    ).first()

    if holiday:
        clinic_error(400, "HOLIDAY", f"Clinic is closed on {holiday.name}")


# --------------------------------------------------
# RULE 3: IDENTIFY THE DOCTOR'S SESSION
# --------------------------------------------------

def get_appointment_session(start_time: time):

    if AM_SESSION_START <= start_time < AM_SESSION_END:
        return "AM"

    elif PM_SESSION_START <= start_time < PM_SESSION_END:
        return "PM"

    clinic_error(400, "OUTSIDE_SESSION", "Clinic is closed at this time")


# --------------------------------------------------
# RULE 4: CHECK DOCTOR'S WEEKLY SCHEDULE
# --------------------------------------------------

def validate_doctor_schedule(
    doctor_id: str,
    appointment_date: date,
    session: str,
    db: Session
):

    day = appointment_date.strftime("%a")

    schedule = db.query(WeeklySchedule).filter(
        WeeklySchedule.doctor_id == doctor_id,
        WeeklySchedule.day == day,
        WeeklySchedule.session == session,
    ).first()

    if not schedule or schedule.status == "OFF":
        clinic_error(400, "DOCTOR_OFF", "Doctor is not at the clinic during this session")

    if schedule.status == "SURGERY":
        clinic_error(400, "SURGERY_SESSION", "Doctor is operating during this session")

    if schedule.status != "OPD":
        clinic_error(400, "DOCTOR_OFF", "Doctor is not available for OPD during this session")


# --------------------------------------------------
# RULE 5: VALIDATE START TIME
# --------------------------------------------------

def validate_start_time(start_time: time):

    if start_time.minute % 10 != 0 or start_time.second != 0 or start_time.microsecond != 0:
        clinic_error(400, "INVALID_START_TIME", "Appointment must start at a 10-minute interval")


# --------------------------------------------------
# RULE 6: CALCULATE APPOINTMENT END TIME
# --------------------------------------------------

def calculate_end_time(
    start_time: time,
    visit_type: str
):

    start_datetime = datetime.combine(
        date.today(),
        start_time
    )

    if visit_type == "NEW":
        duration = timedelta(minutes=20)

    elif visit_type == "FOLLOW_UP":
        duration = timedelta(minutes=10)

    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid visit type. Use NEW or FOLLOW_UP"
        )

    end_datetime = start_datetime + duration

    return end_datetime.time()


# --------------------------------------------------
# RULE 7: CHECK SESSION CLOSING TIME
# --------------------------------------------------

def get_session_end_time(session: str):

    if session == "AM":
        return AM_SESSION_END

    elif session == "PM":
        return PM_SESSION_END

    else:
        raise HTTPException(
            status_code=400,
            detail="Invalid clinic session"
        )


def validate_session_boundary(
    end_time: time,
    session_end_time: time
):

    if end_time > session_end_time:
        clinic_error(400, "ENDS_AFTER_SESSION", "Appointment cannot extend beyond the doctor's session")


# --------------------------------------------------
# RULE 8: VALIDATE DOCTOR AND SPECIALITY
# --------------------------------------------------

def validate_doctor_speciality(
    doctor_id: str,
    speciality: str,
    db: Session
):

    doctor = db.query(Doctor).filter(
        Doctor.doctor_id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    doctor_specialities = [
        item.strip().lower()
        for item in doctor.specialities.split(";")
    ]

    if speciality.strip().lower() not in doctor_specialities:
        clinic_error(400, "SPECIALITY_MISMATCH", f"Doctor does not provide {speciality} speciality")
       


# --------------------------------------------------
# RULE 9: CHECK PATIENT EXISTS
# --------------------------------------------------

def validate_patient(
    patient_id: str,
    db: Session
):

    patient = db.query(Patient).filter(
        Patient.patient_id == patient_id
    ).first()

    if not patient:
        raise HTTPException(
            status_code=404,
            detail="Patient not found. Please register first."
        )


# --------------------------------------------------
# RULE 10: ONE ACTIVE BOOKING PER SPECIALITY
# --------------------------------------------------

def validate_active_speciality_booking(
    patient_id: str,
    speciality: str,
    db: Session
):

    existing_appointment = db.query(Appointment).filter(
        Appointment.patient_id == patient_id,
        func.lower(func.trim(Appointment.speciality))
        == speciality.strip().lower(),
        Appointment.status == "BOOKED"
    ).first()

    if existing_appointment:
        clinic_error(400, "ACTIVE_BOOKING_EXISTS", f"You already have an active appointment for {speciality}")


# --------------------------------------------------
# RULE 11: FOLLOW-UP WITH THE SAME DOCTOR
# --------------------------------------------------

def validate_follow_up_doctor(
    patient_id: str,
    doctor_id: str,
    speciality: str,
    visit_type: str,
    db: Session
):

    if visit_type != "FOLLOW_UP":
        return

    last_completed_visit = db.query(Appointment).filter(
        Appointment.patient_id == patient_id,
        func.lower(func.trim(Appointment.speciality))
        == speciality.strip().lower(),
        Appointment.status == "COMPLETED"
    ).order_by(
        Appointment.appointment_date.desc(),
        Appointment.start_time.desc()
    ).first()

    if not last_completed_visit:
        clinic_error(400, "NO_PREVIOUS_VISIT", "Follow-up requires a previously completed visit in this speciality")

    if last_completed_visit.doctor_id != doctor_id:
        clinic_error(400, "FOLLOW_UP_DIFFERENT_DOCTOR", "Follow-up must be booked with the doctor who completed your last visit")


# --------------------------------------------------
# RULE 12: PREVENT OVERLAPPING APPOINTMENTS
# --------------------------------------------------

def validate_doctor_slot(
    doctor_id: str,
    appointment_date: date,
    start_time: time,
    end_time: time,
    db: Session
):

    existing_appointments = db.query(Appointment).filter(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == appointment_date,
        Appointment.status == "BOOKED"
    ).all()

    new_start = datetime.combine(
        appointment_date,
        start_time
    )

    new_end = datetime.combine(
        appointment_date,
        end_time
    )

    for appointment in existing_appointments:

        existing_start = datetime.combine(
            appointment_date,
            appointment.start_time
        )

        existing_end_time = calculate_end_time(
            appointment.start_time,
            appointment.visit_type
        )

        existing_end = datetime.combine(
            appointment_date,
            existing_end_time
        )

        # Check whether the two appointments overlap
        if new_start < existing_end and new_end > existing_start:
            clinic_error(400, "DOUBLE_BOOKED", "This time slot overlaps with another appointment")


# --------------------------------------------------
# SAME DAY APPOINTMENT RULES
# --------------------------------------------------

def validate_same_day_start(appointment_date: date, start_time: time):
    appointment_datetime = datetime.combine(appointment_date, start_time)
    if appointment_datetime <= get_clinic_now():
        clinic_error(400, "IN_PAST", "Appointment time has already passed")


# --------------------------------------------------
# PATIENT CANCELLATION RULES
# --------------------------------------------------

def validate_patient_cancellation(patient_id: str, appointment_id: int, db: Session):
    appointment = db.query(Appointment).filter(Appointment.appointment_id == appointment_id).first()

    if not appointment:
        raise HTTPException(status_code=404, detail={"reason_code": "NOT_FOUND", "message": "Appointment not found"})

    if appointment.patient_id != patient_id:
        clinic_error(403, "NOT_YOUR_APPOINTMENT", "You cannot cancel another patient's appointment")

    if appointment.status != "BOOKED":
        clinic_error(400, "NOT_ACTIVE", "Appointment is already cancelled or completed")

    appointment_datetime = datetime.combine(appointment.appointment_date, appointment.start_time)
    if appointment_datetime - get_clinic_now() < timedelta(hours=2):
        clinic_error(400, "INSIDE_2_HOURS", "Please contact Staff")

    return appointment


# --------------------------------------------------
# MAIN FUNCTION: RUN ALL BOOKING VALIDATIONS
# --------------------------------------------------

def validate_appointment_booking(
    appointment_data: AppointmentCreate,
    db: Session
):

    # Step 1: Check whether patient exists
    validate_patient(
        appointment_data.patient_id,
        db
    )

    # Step 2: Validate appointment date
    validate_appointment_date(
        appointment_data.appointment_date
    )

    # Step 3: Check whether clinic is open
    validate_clinic_open_date(
        appointment_data.appointment_date,
        db
    )

    # Step 4: Validate start time
    validate_start_time(
        appointment_data.start_time
    )

    validate_same_day_start(
        appointment_data.appointment_date,
        appointment_data.start_time
    )

    # Step 5: Calculate appointment end time
    end_time = calculate_end_time(
        appointment_data.start_time,
        appointment_data.visit_type
    )

    # Step 6: Identify AM or PM session
    session = get_appointment_session(
        appointment_data.start_time
    )

    # Step 7: Check doctor's OPD schedule
    validate_doctor_schedule(
        appointment_data.doctor_id,
        appointment_data.appointment_date,
        session,
        db
    )

    # Step 8: Check doctor provides the speciality
    validate_doctor_speciality(
        appointment_data.doctor_id,
        appointment_data.speciality,
        db
    )

    # Step 9: Check appointment does not exceed session time
    session_end_time = get_session_end_time(session)

    validate_session_boundary(
        end_time,
        session_end_time
    )

    # Step 10: Check follow-up doctor rule
    validate_follow_up_doctor(
        appointment_data.patient_id,
        appointment_data.doctor_id,
        appointment_data.speciality,
        appointment_data.visit_type,
        db
    )

    # Step 11: Check one active booking per speciality
    validate_active_speciality_booking(
        appointment_data.patient_id,
        appointment_data.speciality,
        db
    )

    # Step 12: Check doctor slot availability
    validate_doctor_slot(
        appointment_data.doctor_id,
        appointment_data.appointment_date,
        appointment_data.start_time,
        end_time,
        db
    )

    # Return the calculated end time
    return end_time


def reschedule_appointment(patient_id: str, appointment_id: int, appointment_data: AppointmentCreate, db: Session):
    original = validate_patient_cancellation(patient_id, appointment_id, db)

    try:
        original.status = "CANCELLED"
        db.flush()
        validate_appointment_booking(appointment_data, db)

        replacement = Appointment(**appointment_data.model_dump(), status="BOOKED")
        db.add(replacement)
        db.commit()
        db.refresh(replacement)
        return replacement
    except Exception:
        db.rollback()
        raise
