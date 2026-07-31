# ServiceDesk AI

A small, example-style IT support chatbot. It has one polished chat screen and one lightweight API. There is no login, database, PostgreSQL, Redis, Docker, migrations, or admin panel.

## Requirements

- Python 3.10 or newer
- Node.js and npm
- A Gemini API key only if you want real AI-generated answers

## Run it

### 1. Configure Gemini (optional)

Do this before starting the backend if you want real AI responses:

```powershell
cd C:\Users\mayan\OneDrive\Desktop\IT_Chatbot\backend
Copy-Item .env.example .env
notepad .env
```

Set `GEMINI_API_KEY` and keep `GEMINI_MODEL=gemini-3.5-flash`. Save the file. Never put the key inside the frontend code or commit the `.env` file.

If you are using Command Prompt instead of PowerShell, use these equivalent commands:

```bat
cd C:\Users\mayan\OneDrive\Desktop\IT_Chatbot\backend
copy .env.example .env
notepad .env
```

If you skip this step, the project still runs with its built-in sample IT responses.

### 2. Start the backend

Open PowerShell:

```powershell
cd C:\Users\mayan\OneDrive\Desktop\IT_Chatbot\backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app:app --reload --port 8000
```

### 3. Start the frontend

Open a second PowerShell window:

```powershell
cd C:\Users\mayan\OneDrive\Desktop\IT_Chatbot\frontend
npm install
npm run dev
```

Open http://localhost:5173 in your browser. The backend API runs on http://127.0.0.1:8000.

The backend also supports OpenAI as an optional fallback if its settings are added to `backend/.env`.

## Troubleshooting

- If the frontend cannot get answers, make sure the backend terminal is still running on port 8000.
- If the frontend says that the backend is not running, open a second terminal and run the backend command from step 2.
- If Gemini reports a model or key error, check `GEMINI_API_KEY` and `GEMINI_MODEL` in `backend/.env`, then restart the backend.
- To stop either server, press `Ctrl+C` in its PowerShell window.

## Project structure

```text
IT_Chatbot/
├── backend/
│   ├── app.py
│   └── requirements.txt
└── frontend/
    ├── src/App.tsx
    ├── src/styles.css
    └── package.json
```

## API

- `GET /api/health`
- `POST /api/chat` with `{ "message": "..." }`

The backend uses a local fallback response when no API key is configured, so setup does not depend on any external service.
