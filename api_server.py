from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
import uvicorn
import json
import time
import os
import aiohttp
import asyncio

DB_PATH = "users.json"
CHANNEL_ID = 1477975735368024146
LINES_PER_DAY = 1000
COOLDOWN_SECONDS = 86400

app = FastAPI()

def load_users():
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_users(users):
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)

TXT_PATH = "latest.txt"

def load_latest_txt_lines_local():
    if not os.path.exists(TXT_PATH):
        return []
    with open(TXT_PATH, "r", encoding="utf-8") as f:
        return f.read().splitlines()

@app.get("/get_lines", response_class=PlainTextResponse)
async def get_lines(license: str):
    users = load_users()
    now = time.time()

    user_id = None
    for uid, data in users.items():
        if data.get("license") == license:
            user_id = uid
            break

    if user_id is None:
        raise HTTPException(status_code=400, detail="Invalid license")

    data = users[user_id]
    last_time = data.get("last_time", 0)

    if now - last_time < COOLDOWN_SECONDS:
        remaining = int(COOLDOWN_SECONDS - (now - last_time))
        raise HTTPException(status_code=429, detail=f"Cooldown active: {remaining} seconds remaining")

    lines = load_latest_txt_lines_local()
    if not lines:
        raise HTTPException(status_code=500, detail="No latest.txt file found")

    index = data.get("index", 0)
    chunk = lines[index:index + LINES_PER_DAY]

    if not chunk:
        raise HTTPException(status_code=410, detail="No more lines available in file")

    data["index"] = index + len(chunk)
    data["last_time"] = now
    users[user_id] = data
    save_users(users)

    return "\n".join(chunk)

if __name__ == "__main__":
    port = int(os.getenv("PORT", 8080))
    uvicorn.run("api_server:app", host="0.0.0.0", port=port)
