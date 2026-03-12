"""Quick test: send a small image to /api/ocr and see if logs appear."""
import http.client

# Create a tiny 1x1 PNG in memory
PNG_BYTES = (
    b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01'
    b'\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00'
    b'\x00\x00\x0cIDATx\x9cc\xf8\x0f\x00\x00\x01\x01\x00'
    b'\x05\x18\xd8N\x00\x00\x00\x00IEND\xaeB`\x82'
)

boundary = "----TestBoundary123"
body = (
    f"--{boundary}\r\n"
    f'Content-Disposition: form-data; name="file"; filename="test.png"\r\n'
    f"Content-Type: image/png\r\n\r\n"
).encode() + PNG_BYTES + f"\r\n--{boundary}--\r\n".encode()

conn = http.client.HTTPConnection("127.0.0.1", 8000, timeout=10)
headers = {
    "Content-Type": f"multipart/form-data; boundary={boundary}",
}

print("Sending test upload to /api/ocr ...")
try:
    conn.request("POST", "/api/ocr?output_format=markdown", body=body, headers=headers)
    resp = conn.getresponse()
    print(f"Response: {resp.status} {resp.reason}")
    data = resp.read().decode()[:300]
    print(f"Body: {data}")
except Exception as e:
    print(f"Error: {e}")
finally:
    conn.close()
