import json
import os
import time
from urllib.error import HTTPError
from urllib import request

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel


app = FastAPI(title="ServiceDesk AI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_local_env() -> None:
    """Load simple KEY=value settings without adding a dotenv dependency."""
    env_file = os.path.join(os.path.dirname(__file__), ".env")
    if not os.path.exists(env_file):
        return
    with open(env_file, encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_local_env()


class ChatRequest(BaseModel):
    message: str


def local_answer(message: str) -> str:
    text = message.lower()
    if "samsung" in text or "mobile" in text or "internet" in text or "wifi" in text:
        return "For a Samsung phone with no internet, turn Airplane mode on for 10 seconds and turn it off. Then check whether the issue affects Wi-Fi, mobile data, or both. For Wi-Fi, forget the network and reconnect. For mobile data, confirm Mobile data is enabled, restart the phone, and check your data balance. If other devices also fail on the same Wi-Fi, restart the router or contact the network provider."
    if "laptop" in text or "computer" in text or "device" in text:
        return "For a laptop issue, check the power connection, restart the device, and note the application name and exact error message. If it continues, include your operating system, when it started, and whether other users are affected when creating an IT ticket."
    if "email" in text or "outlook" in text:
        return "For an email problem, check your internet connection, refresh the mailbox, and confirm that the account is not locked. If messages are not sending, note the exact error and whether the problem occurs in both the web and desktop versions."
    if "password" in text:
        return "To reset your corporate password, open the company password portal and choose ‘Forgot password’. Never share your password or verification code with anyone."
    if "vpn" in text:
        return "Try disconnecting and reconnecting the VPN, then restart the affected application. If internal tools still do not load, check that your device time is correct and contact IT support."
    if "software" in text or "access" in text:
        return "Submit a software-access request with the application name, business reason, and your manager’s approval. IT will review the request and confirm access by email."
    return "I can help with IT support questions, access requests, password resets, VPN issues, and ticket preparation. Please include the device, application, and exact error message if something is not working."


def provider_answer(message: str) -> str | None:
    gemini_key = os.getenv("GEMINI_API_KEY", "").strip()
    if gemini_key:
        model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
        payload = json.dumps({
            "system_instruction": {"parts": [{"text": "You are a concise, professional internal IT help-desk assistant. Give practical, step-by-step answers. Ask one clarifying question when important details are missing."}]},
            "contents": [{"role": "user", "parts": [{"text": message}]}],
            "generationConfig": {"temperature": 0.2},
        }).encode()
        req = request.Request(
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
            data=payload,
            headers={"x-goog-api-key": gemini_key, "Content-Type": "application/json"},
            method="POST",
        )
        for attempt in range(3):
            try:
                with request.urlopen(req, timeout=45) as response:
                    data = json.loads(response.read())
                return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            except HTTPError as error:
                if error.code in (429, 500, 502, 503, 504) and attempt < 2:
                    time.sleep(1 + attempt)
                    continue
                try:
                    provider_error = json.loads(error.read().decode("utf-8"))
                    reason = provider_error.get("error", {}).get("message", "Unknown Gemini error")
                except Exception:
                    reason = "Unknown Gemini error"
                if error.code in (400, 401, 403):
                    raise HTTPException(status_code=502, detail=f"Gemini rejected the request ({error.code}): {reason}") from error
                if error.code == 503:
                    raise HTTPException(status_code=503, detail="Gemini is temporarily busy. Please try again in a few seconds.") from error
                raise HTTPException(status_code=502, detail=f"Gemini returned an error ({error.code}): {reason}") from error
            except (KeyError, IndexError) as error:
                raise HTTPException(status_code=502, detail="Gemini returned an empty response. Try asking the question again.") from error
            except Exception as error:
                raise HTTPException(status_code=502, detail="Gemini could not be reached. Check your internet connection and API settings.") from error

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return None
    payload = json.dumps({
        "model": os.getenv("OPENAI_CHAT_MODEL", "gpt-4o-mini"),
        "messages": [
            {"role": "system", "content": "You are a concise, professional internal IT help-desk assistant."},
            {"role": "user", "content": message},
        ],
        "temperature": 0.2,
    }).encode()
    req = request.Request(
        os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1") + "/chat/completions",
        data=payload,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=30) as response:
            data = json.loads(response.read())
        return data["choices"][0]["message"]["content"].strip()
    except HTTPError as error:
        if error.code in (401, 403):
            raise HTTPException(status_code=502, detail="The AI API key was rejected. Check OPENAI_API_KEY in backend/.env.") from error
        raise HTTPException(status_code=502, detail="The AI provider returned an error. Check the API configuration and try again.") from error
    except Exception as error:
        raise HTTPException(status_code=502, detail="The AI provider could not be reached. Check your internet connection and API settings.") from error


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/chat")
def chat(body: ChatRequest) -> dict[str, str]:
    message = body.message.strip()
    if not message:
        return {"reply": "Please enter a question so I can help."}
    return {"reply": provider_answer(message) or local_answer(message)}
