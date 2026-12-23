from sqlalchemy import Column, String, ForeignKey
from app.database.connection import Base

class WeeklySchedule(Base):
    __tablename__ = "weekly_schedule"


    doctor_id = Column(String, ForeignKey("doctors.doctor_id"), primary_key=True)
    day = Column(String, primary_key=True)
    session = Column(String, primary_key=True)
    status = Column(String, nullable=False)