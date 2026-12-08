# CampusHub AI – Fee Concession Management (Full-stack)

This project recreates the approved `campushub_fee_concession_prototype_finalfix.html` workflow using:
- React + Vite frontend
- Node.js + Express API gateway
- Python FastAPI business/data service
- SQLite persistence (local development; replace with PostgreSQL for deployment)

## Architecture
Browser → React (5173) → Express gateway (3001) → FastAPI (8000) → SQLite

Express is the single browser-facing API. It forwards requests to FastAPI. FastAPI owns validation, business rules and persistence.

## Requirements
- Node.js 18+
- Python 3.10+

## Run locally

### 1. Start FastAPI
```bash
cd service
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Swagger docs: http://localhost:8000/docs

### 2. Start Express gateway
Open another terminal:
```bash
cd gateway
npm install
npm run dev
```
Gateway: http://localhost:3001/health

### 3. Start React
Open another terminal:
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

SQLite database is created automatically at `service/campushub.db`. Seed students and two initial example requests are inserted on first run.

## Features implemented
- Four tabs only: Allocation, Configure Concessions, Approvals, History
- Student search by name/admission ID, class and section filters, clear filters, select/change student
- General is first and defaults to Variable
- Fixed and Variable concession configuration
- Custom Concession name
- Inline Edit on each concession card; save, delete/disable and cancel
- Only saved/active configurations offered in Allocation
- Fixed values are read from configuration; variable values are entered per student
- Validation for positive values and percentage <= 100
- Optional remarks, review summary and submit-for-approval
- Request ID generation and Pending queue
- Approve/Reject actions in Approvals and Pending History
- History status cards, counts, filters, clear filter, view details
- Persistent database state across reloads

## Important production integration work
This is a working local full-stack implementation with demo students. Before production:
- Integrate CampusHub authentication/SSO and role-based authorization.
- Replace seeded demo students with the real school student service.
- Configure PostgreSQL and migrations for production.
- Implement actual fee-ledger posting after approval, transactionally and idempotently.
- Add school/tenant scoping to every query and authorization check.
- Add audit events and approval/rejection identity from authenticated users.
- Confirm the school’s discount calculation policy (which fee heads are eligible, rounding, caps, tax/late-fee treatment, effective dates).
- Add automated tests and deployment secrets/configuration.

Approval in this starter changes request status to Approved. It deliberately does not deduct fees or post to a ledger because the actual fee engine contract and calculation policy have not been supplied.
