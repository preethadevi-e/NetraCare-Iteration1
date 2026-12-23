from sqlalchemy import Column,String
from app.database.connection import Base

class Doctor(Base):
    #database table name
    __tablename__="doctors"

    #TableColumns
    doctor_id = Column(String,primary_key=True)
    name = Column(String,nullable=False)
    specialities = Column(String,nullable=False)
    