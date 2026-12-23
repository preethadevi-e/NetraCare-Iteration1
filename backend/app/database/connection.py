from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

#Database Location
BACKEND_DIR = Path(__file__).resolve().parents[2]
DATABASE_PATH = BACKEND_DIR / "netracare.db"
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

#Create Database Engine
#check_same_thread is false bcoz we may get request from different threads to handle we dont want the same thread to be followed
engine = create_engine(DATABASE_URL,connect_args={"check_same_thread":False})

#Create Database Session
#Not a actual db session but a session factory which creates session to operate on db

#SessionLocal is an SessionFactory, it tells whenever i need a db session, use this configuration
SessionLocal = sessionmaker(autocommit = False,autoflush=False,bind=engine)

#BaseClass for all our SQLAlchemy Database Models
Base = declarative_base()