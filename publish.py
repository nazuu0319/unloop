import os, json, re, urllib.request
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
TODAY = datetime.now(KST).strftime("%Y-%m-%d")
API_KEY = os.environ["GEMINI_API_KEY"]
URL = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={API_KEY}"

def load_json(path):
    return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []

ko_data = load_json("issues.json")
if ko_data and ko_data[0].get("date") == TODAY:
    print("Already published today.")
    raise SystemExit(0)

next_num = f"Issue #{len(ko_data) + 1:02d}"
prompt = f"""
You are the chief editor of 'UNLOOP', a global trend & aesthetic magazine for an AI-era game director.
Today is {TODAY}. Issue number is {next_num}.
Search the latest global news and curate 4 high-quality articles:
- 2 articles in category "AI & Creative Tech" (AI agents, world models, game AI, creative tech)
- 2 articles in category "Aesthetic & Storytelling" (indie/AAA game direction, animation, webtoon, narrative design)

Style rules:
- "summary": Dry, objective journalism tone.
- "title", "subtitle", "editorNote", "takeaway": Literary, poetic, reflective essay tone.
- Localize naturally for each language (KO, EN, JA, ZH) using native magazine registers, NOT literal translation.
- For "image", use a valid Unsplash URL matching the topic.

Return ONLY valid JSON with exact keys "ko", "en", "ja", "zh". Each language value must be an object:
{{"id":"{TODAY}","issueNumber":"{next_num}","date":"{TODAY}","title":"...","subtitle":"...","editorNote":"...","articles":[{{"id":"art-{TODAY}-1","category":"AI & Creative Tech","title":"...","summary":"...","takeaway":"...","linkText":"...","linkUrl":"...","image":"https://images.unsplash.com/photo-1555066931-4365d14bab8c?auto=format&fit=crop&w=1000&q=80"}}]}}
"""

body = json.dumps({
    "contents": [{"parts": [{"text": prompt}]}],
    "tools": [{"google_search": {}}]
}).encode("utf-8")

req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req) as res:
    text = json.loads(res.read().decode("utf-8"))["candidates"][0]["content"]["parts"][0]["text"]

match = re.search(r"\{.*\}", text, re.S)
result = json.loads(match.group(0))

for lang, fname in [("ko", "issues.json"), ("en", "issues_en.json"), ("ja", "issues_ja.json"), ("zh", "issues_zh.json")]:
    data = load_json(fname)
    data.insert(0, result[lang])
    with open(fname, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

print(f"Published {next_num} for 4 languages.")
