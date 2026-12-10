import os, json, re, urllib.request, urllib.error
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).strftime("%Y-%m-%d")
API_KEY = os.environ["GEMINI_API_KEY"]

def load_json(p): return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []

ko_data = load_json("issues.json")
if ko_data and ko_data[0].get("date") == TODAY:
    print("Already published today.")
    raise SystemExit(0)

def get_model():
    url = f"https://generativelanguage.googleapis.com/v1beta/models?key={API_KEY}"
    with urllib.request.urlopen(url) as r:
        models = json.loads(r.read().decode("utf-8")).get("models", [])
    valid = [m["name"] for m in models if "generateContent" in m.get("supportedGenerationMethods", [])]
    for kw in ["gemini-2.5-flash", "gemini-2.0-flash", "flash", "gemini"]:
        for m in valid:
            if kw in m and "lite" not in m and "tts" not in m and "image" not in m:
                return m
    return valid[0]

def call_gemini(prompt):
    url = f"https://generativelanguage.googleapis.com/v1beta/{get_model()}:generateContent?key={API_KEY}"
    for payload in [
        {"contents": [{"parts": [{"text": prompt}]}], "tools": [{"google_search": {}}]},
        {"contents": [{"parts": [{"text": prompt}]}]}
    ]:
        try:
            req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req) as res:
                return json.loads(res.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]
        except urllib.error.HTTPError:
            continue
    raise RuntimeError("Gemini API call failed")

next_num = f"Issue #{len(ko_data) + 1:02d}"
prompt = f"""You are the chief editor of 'UNLOOP', a global trend & aesthetic magazine for an AI-era game director.
Today is {TODAY}. Issue number is {next_num}.
Search the latest global news and curate 4 high-quality articles: 2 in "AI & Creative Tech", 2 in "Aesthetic & Storytelling".
Style: "summary" in dry objective journalism tone; "title", "subtitle", "editorNote", "takeaway" in literary, poetic essay tone.
Localize naturally for KO, EN, JA, ZH (native magazine registers, no literal translation). Use valid Unsplash image URLs matching the topic.
Return ONLY valid JSON with keys "ko", "en", "ja", "zh". Each value must be:
{{"id":"{TODAY}","issueNumber":"{next_num}","date":"{TODAY}","title":"...","subtitle":"...","editorNote":"...","articles":[{{"id":"art-{TODAY}-1","category":"AI & Creative Tech","title":"...","summary":"...","takeaway":"...","linkText":"...","linkUrl":"...","image":"https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=1000&q=80"}}]}}"""

result = json.loads(re.search(r"\{.*\}", call_gemini(prompt), re.S).group(0))
for lang, fname in [("ko", "issues.json"), ("en", "issues_en.json"), ("ja", "issues_ja.json"), ("zh", "issues_zh.json")]:
    data = load_json(fname)
    data.insert(0, result[lang])
    with open(fname, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
