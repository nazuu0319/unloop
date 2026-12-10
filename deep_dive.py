import os, json, re, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
NOW = datetime.now(KST)
TODAY = NOW.strftime("%Y-%m-%d")
UID = f"dd-{TODAY}-{int(NOW.timestamp())}"
TOPIC = os.environ["TOPIC"]
API_KEY = os.environ["GEMINI_API_KEY"]

def load_json(p): return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []

def get_models():
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"
    with urllib.request.urlopen(url) as r:
        models = json.loads(r.read().decode("utf-8")).get("models", [])
    bad = ("tts", "image", "audio", "embedding", "live", "vision", "aqa")
    valid = [m["name"] for m in models if "generateContent" in m.get("supportedGenerationMethods", []) and not any(b in m["name"] for b in bad)]
    flash = [m for m in valid if "flash" in m]
    return (flash + [m for m in valid if m not in flash])[:8]

def call_gemini(prompt):
    errors = []
    for model in get_models():
        url = f"https://generativelanguage.googleapis.com/v1beta/{model}:generateContent?key={API_KEY}"
        for payload in [
            {"contents": [{"parts": [{"text": prompt}]}], "tools": [{"google_search": {}}]},
            {"contents": [{"parts": [{"text": prompt}]}]}
        ]:
            try:
                req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=90) as res:
                    print(f"Success with {model}")
                    return json.loads(res.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
            except urllib.error.HTTPError as e:
                err_body = e.read().decode("utf-8", errors="ignore")[:200]
                errors.append(f"{model} -> HTTP {e.code}: {err_body}")
            except Exception as e:
                errors.append(f"{model} -> {e}")
    raise RuntimeError("All models failed:\n" + "\n".join(errors[:5]))

prompt = f"""You are the chief editor of 'UNLOOP', a trend & aesthetic magazine for an AI-era game director.
Create a DEEP DIVE special issue on the topic: "{TOPIC}". Date: {TODAY}.
Write 3 in-depth articles exploring different angles of this topic.
Style: "summary" in dry objective journalism tone; "title", "subtitle", "editorNote", "takeaway" in literary, poetic essay tone.
Localize naturally for KO, EN, JA, ZH (native magazine registers, no literal translation). Use valid Unsplash image URLs matching the topic.
Return ONLY valid JSON with keys "ko", "en", "ja", "zh". Each value must be:
{{"id":"{UID}","issueNumber":"DEEP DIVE","date":"{TODAY}","title":"...","subtitle":"...","editorNote":"...","articles":[{{"id":"{UID}-1","category":"Deep Dive","title":"...","summary":"...","takeaway":"...","linkText":"...","linkUrl":"...","image":"https://images.unsplash.com/photo-1518709268805-4e9042af9f23?auto=format&fit=crop&w=1000&q=80"}}]}}"""

result = json.loads(re.search(r"\{.*\}", call_gemini(prompt), re.S).group(0))
for lang, fname in [("ko", "issues.json"), ("en", "issues_en.json"), ("ja", "issues_ja.json"), ("zh", "issues_zh.json")]:
    data = load_json(fname)
    data.insert(0, result[lang])
    with open(fname, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
