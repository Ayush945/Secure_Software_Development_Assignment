"""Manual check for step 9. Run with: python check_step9.py"""
import os
import tempfile

from main import create_app

path = os.path.join(tempfile.mkdtemp(), "check.db")
app = create_app("sqlite:///" + path)
client = app.test_client()

response = client.post("/register", json={"username": "a" * 20000})
print("1. Huge request  (413) ->", response.status_code, response.get_json())

response = client.get("/events")
print("2. Normal request (200) ->", response.status_code)
for name in ("X-Content-Type-Options", "X-Frame-Options", "Content-Security-Policy",
             "Referrer-Policy", "Cache-Control"):
    print("  ", name, "=", response.headers.get(name))