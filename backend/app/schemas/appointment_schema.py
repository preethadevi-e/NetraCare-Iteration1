from pydantic import BaseModel
from datetime import date, time


# Data received from the patient
class AppointmentCreate(BaseModel):
    patient_id: str
    doctor_id: str
    speciality: str
    appointment_date: date
    start_time: time
    visit_type: str


# Data returned by the backend
class AppointmentResponse(BaseModel):
    appointment_id: int
    patient_id: str
    doctor_id: str
    speciality: str
    appointment_date: date
    start_time: time
    visit_type: str
    status: str
    patient_name: str | None = None
    doctor_name: str | None = None

    model_config = {"from_attributes": True}