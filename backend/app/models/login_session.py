
from sqlalchemy import Column, String, DateTime
from app.database.connection import Base


class LoginSession(Base):
    __tablename__ = "login_sessions"

    token = Column(String, primary_key=True)
    role = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    display_name = Column(String, nullable=False)
    expires_at = Column(DateTime, nullable=False)
