# NetraCare Iteration 1

NetraCare is a React and FastAPI clinic booking application with separate patient, staff, and doctor portals.

## Requirements

- Python 3.11+
- Node.js 20+
- A virtual environment for Python

## Start the backend

From the repository root:

```bash
cd backend
source ../venv/bin/activate
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

The API is available at `http://127.0.0.1:8000`, with Swagger documentation at `http://127.0.0.1:8000/docs`.

## Start the frontend

Open a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Demo logins

- Patient: Asha Verma / `9000000001`
- Doctor: choose a doctor from the list
- Staff: enter any staff name

## Main API checks

- `GET /login/doctors`
- `GET /slots`
- `POST /appointments/`
- `GET /patients/{patient_id}/appointments`
- `POST /staff/appointments`
- `GET /doctors/{doctor_id}/schedule`

The backend validates the 30-day booking window, clinic closures, doctor schedules, session boundaries, durations, active bookings, follow-up rules, overlaps, and cancellation rules.
