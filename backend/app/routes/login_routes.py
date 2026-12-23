
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database.dependencies import get_db
from app.models.doctor import Doctor
from app.schemas.auth_schema import (
    PatientLoginRequest,
    DoctorLoginRequest,
    StaffLoginRequest
)
from app.services.auth_services import (
    patient_login,
    doctor_login,
    staff_login,
    get_session_by_token
)

router = APIRouter(prefix="/login", tags=["Login"])

security = HTTPBearer()


@router.get("/doctors")
def get_doctors_for_login(db: Session = Depends(get_db)):
    doctors = db.query(Doctor).all()

    return [
        {
            "doctor_id": doctor.doctor_id,
            "name": doctor.name
        }
        for doctor in doctors
    ]


@router.post("/patient")
def login_patient(
    data: PatientLoginRequest,
    db: Session = Depends(get_db)
):
    return patient_login(
        db,
        data.name,
        data.mobile,
        data.year_of_birth
    )


@router.post("/doctor")
def login_doctor(
    data: DoctorLoginRequest,
    db: Session = Depends(get_db)
):
    return doctor_login(db, data.doctor_id)


@router.post("/staff")
def login_staff(
    data: StaffLoginRequest,
    db: Session = Depends(get_db)
):
    return staff_login(db, data.name)


@router.post("/logout")
def logout(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    session = get_session_by_token(db, credentials.credentials)

    db.delete(session)
    db.commit()

    return {"message": "Logged out successfully"}
