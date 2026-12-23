
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from app.database.connection import SessionLocal
from app.services.auth_services import get_session_by_token


# Database connection
def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()


# Read the Bearer token from the request
security = HTTPBearer(auto_error=False)


def get_current_session(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Please log in first"
        )

    session = get_session_by_token(
        db,
        credentials.credentials
    )

    return session


# Check whether the logged-in user has the required role
def require_role(*allowed_roles):

    def check_role(
        current_session=Depends(get_current_session)
    ):
        if current_session.role not in allowed_roles:
            raise HTTPException(
                status_code=403,
                detail="You do not have permission to perform this action"
            )

        return current_session

    return check_role
