from sqlalchemy import Column,String,Integer
from app.database.connection import Base

class Patient(Base):
    __tablename__ = "patients"

    patient_id = Column(String,primary_key=True)
    name = Column(String,nullable=False)
    mobile = Column(String,unique=True)
    year_of_birth = Column(Integer,nullable=False)
    