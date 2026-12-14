import json
import os
import re
from datetime import datetime, timezone
from urllib import error, request

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY secret is missing.")

MODELS_TO_TRY = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]

PROMPT = """
أنت مدير قناة يوتيوب متخصصة في قصص الرعب الكرتونية باللغة العربية.
أنشئ فكرة فيديو واحدة مشوقة للجمهور العربي بخطاف قوي في أول 5 ثوانٍ، مع:
1. عنوان مقترح
2. خطاف افتتاحي
3. ملخص قصة كرتونية مشوقة (حوالي 120 كلمة)
4. وصف قصير وكلمات مفتاحية

أعد النتيجة بصيغة JSON صالحة فقط بالمفاتيح التالية:
title, hook, story, description, keywords
""".strip()

payload = {
    "contents": [{"parts": [{"text": PROMPT}]}],
    "generationConfig": {"responseMimeType": "application/json"},
}

data = None
used_model = None
last_http_error = None

for model_name in MODELS_TO_TRY:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model_name}:generateContent?key={API_KEY}"
    )
    req = request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            used_model = model_name
            break
    except error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        last_http_error = f"HTTP {e.code} on {model_name}: {body}"
        if e.code == 404:
            continue
        raise RuntimeError(f"Gemini API {last_http_error}") from e
    except error.URLError as e:
        raise RuntimeError(f"Network error calling Gemini API: {e.reason}") from e

if data is None:
    raise RuntimeError(f"All model attempts failed. Last error: {last_http_error}")

candidates = data.get("candidates") or []
if not candidates:
    raise RuntimeError(f"No candidates returned: {json.dumps(data, ensure_ascii=False)}")

parts = (candidates[0].get("content") or {}).get("parts") or []
text_out = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
if not text_out:
    raise RuntimeError("Empty text response from Gemini API.")

cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text_out, flags=re.IGNORECASE).strip()
try:
    parsed = json.loads(cleaned)
except json.JSONDecodeError:
    parsed = {"raw_text": cleaned}

output = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "model": used_model,
    "content_plan": parsed,
}

os.makedirs("data", exist_ok=True)
with open("data/latest_story.json", "w", encoding="utf-8") as f:
    json.dump(output, f, ensure_ascii=False, indent=2)

print(f"Saved story plan using {used_model} to data/latest_story.json successfully.")
