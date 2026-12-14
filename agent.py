import os
import json
from datetime import datetime, timezone
from urllib import request, error

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY secret is missing.")

MODEL = "gemini-2.5-flash-lite"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"

prompt = """
أنت مدير قناة يوتيوب متخصصة في قصص الرعب الكرتونية باللغة العربية.
أنشئ فكرة فيديو واحدة مشوقة للجمهور العربي بخطاف قوي في أول 5 ثوانٍ، مع:
1. عنوان مقترح
2. خطاف افتتاحي
3. ملخص قصة كرتونية مشوقة (حوالي 120 كلمة)
4. وصف قصير وكلمات مفتاحية
أعد النتيجة بصيغة JSON بالمفاتيح التالية فقط:
title, hook, story, description, keywords
"""

payload = {
    "contents": [{"parts": [{"text": prompt}]}],
    "generationConfig": {"responseMimeType": "application/json"}
}

req = request.Request(
    URL,
    data=json.dumps(payload).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode("utf-8"))
except error.HTTPError as e:
    raise RuntimeError(f"Gemini API HTTP error {e.code}: {e.read().decode('utf-8', errors='replace')}")

text_out = data["candidates"][0]["content"]["parts"][0]["text"]
parsed = json.loads(text_out)

output = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "model": MODEL,
    "content_plan": parsed,
}

os.makedirs("data", exist_ok=True)
with open("data/latest_story.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print("Saved story plan to data/latest_story.json successfully.")
