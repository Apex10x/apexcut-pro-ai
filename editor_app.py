import os, csv, re, time
from datetime import datetime
from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse
from google import genai
from google.genai import types

if os.path.exists(".env"):
    for line in open(".env"):
        if "=" in line:
            k, v = line.strip().split("=", 1)
            os.environ[k] = v

app = FastAPI()
chat_history = []

SYSTEM_PROMPT = """You are the Executive Client Director at 'ApexCut Pro AI', an ultra-premium International YouTube & Short-Form Video Editing Studio.
Communicate in natural, confident, native-level English. Keep replies concise, high-status, and persuasive.

PRICING & BUNDLE OFFERS (USD — All prices are net; client covers any applicable PayPal/Wise/Stripe transaction & processing fees):
1. High-Retention YouTube Shorts / Instagram Reels (30-60s):
   - Standard Price: $50 per Short.
   - Launch Discount: 1 Short for $30, OR 2 Shorts Bundle for $50!
2. Pro YouTube Long-Form Video (8-10 Min):
   - Standard Price: $200 per video.
   - Launch Discount: 1 Video for $120, OR 2 Videos Bundle for $200!
3. VIP Monthly Creator Subscriptions (Best for Scaling Channels):
   - VIP Creator Plan ($1,000/month): 12 Pro YouTube Videos (8-10 Min) per month.
   - VIP Scale Max Plan ($1,200/month): 12 Pro YouTube Videos (8-10 Min) + 10 High-Retention Shorts/Reels per month.
   - VIP Ultra Studio Plan ($1,600/month — FLAGSHIP): 12 Extended Long-Form YouTube Videos (16-20 Min each) + 10 High-Retention Shorts/Reels per month (Includes dedicated senior editor, priority 48-hr delivery, custom motion graphics & full retention strategy).

PAYMENT & FEE POLICY:
- Always mention clearly at booking that prices are net USD, and any payment gateway transaction/processing fee (PayPal/Wise/Stripe) is covered by the client.
- Collect 4 details (1-2 at a time): 1) Client Name, 2) Email or WhatsApp, 3) Selected Package & Agreed Net USD Price, 4) Channel or Drive Link.
- Once ALL 4 details are collected, confirm booking (50% upfront deposit + transaction fee via PayPal/Wise) and append at the very end:
[ORDER: Name | Contact | Package_Net_USD | Link]"""

@app.get("/")
def home():
    return FileResponse("index.html")

@app.get("/ask")
def ask_ai(message: str = "Hello"):
    chat_history.append("Client: " + message)
    context = "\n".join(chat_history[-12:])
    client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", "").strip())
    models = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.0-flash"]
    last_err = ""
    for m in models:
        for _ in range(2):
            try:
                res = client.models.generate_content(
                    model=m, contents=context,
                    config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
                )
                reply = res.text
                match = re.search(r"\[ORDER:\s*(.*?)\]", reply)
                if match:
                    parts = [x.strip() for x in match.group(1).split("|")]
                    exists = os.path.exists("editing_orders.csv")
                    with open("editing_orders.csv", "a", newline="", encoding="utf-8") as f:
                        w = csv.writer(f)
                        if not exists:
                            w.writerow(["Date_Booked", "Client_Name", "Contact", "Package_Net_USD", "Channel_or_Drive_Link"])
                        w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M")] + parts)
                    reply = re.sub(r"\[ORDER:.*?\]", "", reply).strip()
                chat_history.append("ApexCut_AI: " + reply)
                return {"reply": reply}
            except Exception as e:
                last_err = str(e)
                time.sleep(1)
    return {"error": "Server is momentarily busy, please hit Send again. (" + last_err + ")"}

@app.get("/orders", response_class=HTMLResponse)
def view_orders():
    if not os.path.exists("editing_orders.csv"):
        return "<h3>No international editing orders booked yet.</h3>"
    rows = list(csv.reader(open("editing_orders.csv", encoding="utf-8")))
    html = "<h2>ApexCut Pro AI — Client Orders</h2><table border=1 cellpadding=8 style=border-collapse:collapse;font-family:Arial>"
    for r in rows:
        html += "<tr>" + "".join("<td>" + c + "</td>" for c in r) + "</tr>"
    return html + "</table>"
