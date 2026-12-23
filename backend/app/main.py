from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.appointment_routes import router as appointment_router
from app.routes.doctor_routes import router as doctor_router
from app.routes.patient_routes import router as patient_router
from app.routes.staff_routes import router as staff_router
from app.routes.availability_routes import router as availability_router
from app.routes.doctor_schedule_routes import router as doctor_schedule_router

from app.database.connection import Base, engine
from app.database.load_doctors import load_doctors
from app.database.load_patients import load_patients
from app.database.load_holidays import load_holidays
from app.database.load_schedule import load_schedule
from app.models.login_session import LoginSession
from app.routes.login_routes import router as login_router

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="NetraCare API",
    description="Clinic Appointment Booking System",
    version="1.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*" , "OPTIONS"],
    allow_headers=["*"],
)

@app.on_event("startup")
def load_data_pack():
    load_doctors()
    load_patients()
    load_holidays()
    load_schedule()

app.include_router(appointment_router)
app.include_router(doctor_router)
app.include_router(patient_router)
app.include_router(staff_router)
app.include_router(availability_router)
app.include_router(doctor_schedule_router)
app.include_router(login_router)

@app.get("/")
def home():
    return {
        "message": "Welcome to NetraCare Clinic"
    }