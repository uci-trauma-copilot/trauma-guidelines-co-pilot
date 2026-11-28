# Trauma Guidelines Co-Pilot

Answers trauma care questions from the EAST practice management guidelines, with citations to the exact guideline page.

## Setup

Copy `.env.sample` to `.env` and fill in the keys. `APP_PASSCODE` is the passcode the login page asks for.

## Run the front end

Needs Node 20.19 or newer, and the backend running on port 8000.

```
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and sign in with the passcode.

Build with `npm run build`. Run tests with `npm test`.
