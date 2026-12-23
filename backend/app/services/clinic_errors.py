from fastapi import HTTPException


def clinic_error(status_code: int, reason_code: str, message: str):
    raise HTTPException(
        status_code=status_code,
        detail={"reason_code": reason_code, "message": message},
    )
