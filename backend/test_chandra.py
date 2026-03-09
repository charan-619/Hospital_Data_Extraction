import requests
import base64
import os

url = "https://foamier-kacy-unbegged.ngrok-free.dev/v1/chat/completions"
# Create a tiny 1x1 black png
tiny_png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAACklEQVR4nGMAAQAABQABDQottAAAAABJRU5ErkJggg==")
data_url = "data:image/png;base64," + base64.b64encode(tiny_png).decode("utf-8")

# Let's see if the model truncates a long generation when we ask it to just print a long string
prompt = "Please count from 1 to 1000. Write out each number in words, e.g. one, two, three. Do not stop until you reach 1000."

request_body = {
    "model": "chandra-ocr",
    "messages": [
        {"role": "user", "content": [{"type": "image_url", "image_url": {"url": data_url}}, {"type": "text", "text": prompt}]}
    ],
    "temperature": 0.0,
    "max_tokens": 8192,
}

print("sending request...")
resp = requests.post(url, json=request_body)
print(resp.status_code)
try:
    j = resp.json()
    print("Finish reason:", j["choices"][0].get("finish_reason"))
    print("Content len:", len(j["choices"][0]["message"]["content"]))
    print("Response snippet:", j["choices"][0]["message"]["content"][-100:])
except Exception as e:
    print("Failed to parse JSON response:", e)
    print("Raw text:", resp.text[:500])
