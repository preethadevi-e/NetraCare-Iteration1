# NetraCare Eye Clinic — Iteration 1

A classroom project for clinic appointment booking, built with React, FastAPI, Pydantic and SQLite. It follows the supplied Iteration 1 handout. The project uses synthetic patient and doctor data only.

## Project structure

```text
NetraCare/
├── backend/
│   ├── app/
│   │   ├── database/       # SQLite connection, dependencies and CSV loaders
│   │   ├── models/         # SQLAlchemy database tables
│   │   ├── schemas/        # Pydantic request/response models
│   │   ├── routes/         # FastAPI endpoints by user role/feature
│   │   ├── services/       # Login and central booking rules
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/              # Optional automated rule-pack tests
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── pages/          # Login and dashboards
│       ├── services/       # API connection
│       └── components/     # Reusable UI components (as added)
├── data-pack-01/           # Canonical CSV data and optional stretch fixtures
└── docs/                   # Iteration handout and capstone brief
```

The CSV files have one canonical home in `data-pack-01/`. The app creates `backend/netracare.db` on first run; the database itself is intentionally not included in this source ZIP.

## Requirements

- Python 3.10 or newer
- Node.js 20.19+ or 22.12+ recommended for the current Vite version
- npm

## Run the backend

Open Terminal 1 from the project root:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API documentation: http://127.0.0.1:8000/docs

## Run the frontend

Open Terminal 2 from the project root:

```bash
cd frontend
npm ci
npm run dev
```

Open the URL printed by Vite, usually http://localhost:5173.

## Demo logins

- Patient: name `Asha Verma`, mobile `9000000001`
- Doctor: choose a doctor from the list
- Staff: enter any staff name

Patient login uses the name and mobile number as specified in the Iteration 1 handout. These are classroom demo logins, not production authentication.

## Included Iteration 1 capabilities

- Load the five doctors, 25 synthetic patients, weekly OPD/SURGERY/OFF schedule and clinic holidays from CSV.
- Patient, doctor and staff demo login with backend role checks.
- Patient sees and manages only their own appointments. The doctor list and available-slot endpoint require an authenticated session; the separate doctor-name list used by the login screen remains public so doctors can choose their login identity.
- Staff views all appointments with day and doctor filters, registers/finds walk-in patients, books and cancels at any time.
- Doctor sees their own daily schedule and marks visits completed.
- New consultations are 20 minutes; follow-ups are 10 minutes.
- Patients and Staff can search available slots only after login. Patient and Staff date pickers allow booking from today; the backend excludes elapsed slots today.
- 10-minute start-time increments, session boundaries, doctor availability, speciality, holidays, Sunday closure, booking window, overlap and active-speciality rules are checked in the backend.
- Follow-up must be with the doctor who completed the patient's previous visit in that speciality.
- Patient cancellation within two hours is refused with a request to contact Staff.
- Cancelled slots become available again.

## Verification notes

- Backend Python compilation completed successfully.
- The 38 optional rule-pack tests pass.
- API smoke checks passed for the login doctor list, authenticated doctor list, authenticated slot lookup, and Staff day/doctor filters.
- The frontend dependency installation did not finish in the build environment, so a production frontend build could not be verified here. Run `npm ci` and `npm run build` locally before submission.

## Run the optional automated rule tests

The stretch fixture contains 38 rule cases and uses a fixed clinic clock. From the project root:

```bash
cd backend
source .venv/bin/activate
CLINIC_NOW=2026-11-02T10:00:00 PYTHONPATH=. pytest -q
```

Expected result: 38 tests pass. These tests exercise the central rule functions; they are not a substitute for manually testing the complete API and browser flows in the handout.

## Important notes

- Iteration 1 does not include AI, RAG or agent features.
- Doctor leave management and rescheduling are outside the required Iteration 1 scope; rescheduling is listed as a stretch goal in the handout.
- The automated rule pack is an optional stretch feature, retained here because it is already implemented and passing.
- This is an educational demo. Do not use real patient information or deploy it publicly. A production clinic system would need proper authentication, security review, audit logging, backups and privacy controls.
