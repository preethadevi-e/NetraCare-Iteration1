from sqlalchemy import Column, String, Date
from app.database.connection import Base

class Holiday(Base):
    __tablename__ = "holidays"

    date = Column(Date, primary_key=True)
    name = Column(String, nullable=False)