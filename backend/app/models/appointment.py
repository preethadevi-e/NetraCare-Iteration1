from sqlalchemy import Column, Integer, String, Date, Time, ForeignKey
from app.database.connection import Base

class Appointment(Base):
    __tablename__ = "appointments"

    appointment_id = Column(Integer, primary_key=True, autoincrement=True)

    patient_id = Column(String, ForeignKey("patients.patient_id"), nullable=False)

    doctor_id = Column(String, ForeignKey("doctors.doctor_id"), nullable=False)

    speciality = Column(String, nullable=False)

    appointment_date = Column(Date, nullable=False)

    start_time = Column(Time, nullable=False)

    visit_type = Column(String, nullable=False)

    status = Column(String, nullable=False)