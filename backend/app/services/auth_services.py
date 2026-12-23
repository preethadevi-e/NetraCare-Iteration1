
from datetime import datetime, timedelta
from secrets import token_urlsafe

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.patient import Patient
from app.models.doctor import Doctor
from app.models.login_session import LoginSession


# --------------------------------------------------
# 1. CREATE LOGIN SESSION
# --------------------------------------------------

def create_session(
    db: Session,
    role: str,
    user_id: str,
    display_name: str
):
    token = token_urlsafe(32)

    session = LoginSession(
        token=token,
        role=role,
        user_id=user_id,
        display_name=display_name,
        expires_at=datetime.utcnow() + timedelta(hours=12)
    )

    db.add(session)
    db.commit()

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": role,
        "user_id": user_id,
        "display_name": display_name
    }


# --------------------------------------------------
# 2. PATIENT LOGIN
# --------------------------------------------------

def patient_login(
    db: Session,
    name: str,
    mobile: str,
    year_of_birth: int
):
    patient = db.query(Patient).filter(
        Patient.mobile == mobile
    ).first()

    if patient:
        if patient.name.strip().lower() != name.strip().lower():
            raise HTTPException(
                status_code=401,
                detail="Name does not match this mobile number"
            )

    else:
        # Generate the next patient ID
        patient_ids = db.query(Patient.patient_id).all()

        numbers = [
            int(patient_id[1:])
            for (patient_id,) in patient_ids
            if patient_id.startswith("P")
            and patient_id[1:].isdigit()
        ]

        next_number = max(numbers, default=0) + 1

        patient = Patient(
            patient_id=f"P{next_number:02d}",
            name=name.strip(),
            mobile=mobile.strip(),
            year_of_birth=year_of_birth
        )

        db.add(patient)
        db.commit()
        db.refresh(patient)

    return create_session(
        db,
        "PATIENT",
        patient.patient_id,
        patient.name
    )


# --------------------------------------------------
# 3. DOCTOR LOGIN
# --------------------------------------------------

def doctor_login(db: Session, doctor_id: str):

    doctor = db.query(Doctor).filter(
        Doctor.doctor_id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=404,
            detail="Doctor not found"
        )

    return create_session(
        db,
        "DOCTOR",
        doctor.doctor_id,
        doctor.name
    )


# --------------------------------------------------
# 4. STAFF LOGIN
# --------------------------------------------------

def staff_login(db: Session, name: str):

    if not name.strip():
        raise HTTPException(
            status_code=400,
            detail="Staff name is required"
        )

    return create_session(
        db,
        "STAFF",
        name.strip(),
        name.strip()
    )


# --------------------------------------------------
# 5. GET SESSION USING TOKEN
# --------------------------------------------------

def get_session_by_token(db: Session, token: str):

    session = db.query(LoginSession).filter(
        LoginSession.token == token
    ).first()

    if not session:
        raise HTTPException(
            status_code=401,
            detail="Invalid login session"
        )

    if session.expires_at <= datetime.utcnow():

        db.delete(session)
        db.commit()

        raise HTTPException(
            status_code=401,
            detail="Login session has expired"
        )

    return session
