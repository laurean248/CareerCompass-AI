import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()
model = os.getenv("LLM_MODEL")
key = os.getenv("LLM_API_KEY")
print("Model:", model)
print("Key loaded:", bool(key))

url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
payload = {"contents": [{"parts": [{"text": "Say hi in one word."}]}]}

start = time.time()
try:
    r = requests.post(
        url,
        headers={"x-goog-api-key": key},
        json=payload,
        timeout=60,
    )
    print("Status:", r.status_code, "in", round(time.time() - start, 1), "seconds")
    print(r.text[:400])
except Exception as e:
    print("Failed after", round(time.time() - start, 1), "seconds:", e)