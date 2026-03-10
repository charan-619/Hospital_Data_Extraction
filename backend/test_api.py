import asyncio
from main import app, _get_config
from fastapi.testclient import TestClient
import json
import base64

client = TestClient(app)

def test_ocr(engine="mock"):
    print(f"\n--- Testing Engine: {engine} ---")
    
    # Create fake image
    fake_img = b"fake image content"
    
    response = client.post(
        "/api/ocr",
        files={"file": ("test.png", fake_img, "image/png")}
    )
    
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Engine: {data.get('text', '')[:50]}")
        print("Structured Data Key:", list(data.get("structured_data", {}).keys())[:3] if data.get("structured_data") else None)
    else:
        print(f"Error: {response.text}")

if __name__ == "__main__":
    test_ocr("mock")
