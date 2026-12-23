
from pydantic import BaseModel, Field


class PatientLoginRequest(BaseModel):
    name: str
    mobile: str
    # Temporary default for the existing required Patient field.
    # We can collect the real year of birth in a profile step later.
    year_of_birth: int = Field(default=2000, ge=1900, le=2100)


class DoctorLoginRequest(BaseModel):
    doctor_id: str


class StaffLoginRequest(BaseModel):
    name: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    user_id: str
    display_name: str
