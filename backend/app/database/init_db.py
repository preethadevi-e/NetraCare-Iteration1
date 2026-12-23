from app.database.connection import engine,Base

#import Doctors model
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.models.weekly_schedule import WeeklySchedule
from app.models.holiday import Holiday
from app.models.appointment import Appointment


#Create all database tables
Base.metadata.create_all(bind=engine)

print("Netracare tables created successfully")