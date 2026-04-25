import urllib.request
import urllib.parse
import json
import os
import feedparser

from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

url = (
    "https://api.coingecko.com/api/v3/simple/price"
    "?ids=bitcoin,ethereum"
    "&vs_currencies=usd"
    "&include_24hr_change=true"
)

with urllib.request.urlopen(url) as response:
    data = json.loads(response.read().decode())

btc_price = data["bitcoin"]["usd"]
btc_change = data["bitcoin"]["usd_24h_change"]

eth_price = data["ethereum"]["usd"]
eth_change = data["ethereum"]["usd_24h_change"]
feed = feedparser.parse("https://www.coindesk.com/arc/outboundfeeds/rss/")
news_titles = []

for entry in feed.entries[:3]:
    news_titles.append(entry.title)

news_text = "\n".join([f"📰 {title}" for title in news_titles])

positive_words = ["rally", "gain", "rise", "bullish", "surge", "up"]
negative_words = ["hack", "freeze", "arrest", "drop", "crash", "loss", "fallout"]

score = 0

for title in news_titles:
    lowered = title.lower()

    for word in positive_words:
        if word in lowered:
            score += 1

    for word in negative_words:
        if word in lowered:
            score -= 1

if score > 0:
    sentiment = "Bullish 📈"
    summary = "Positive momentum appears in recent headlines."
elif score < 0:
    sentiment = "Bearish 📉"
    summary = "Recent negative news weighs on market sentiment."
else:
    sentiment = "Neutral ⚖️"
    summary = "Mixed signals in the latest headlines."

message = (
    "📈 Crypto Pulse\n\n"
    f"₿ BTC: ${btc_price} ({btc_change:.2f}% / 24h)\n"
    f"♦ ETH: ${eth_price} ({eth_change:.2f}% / 24h)\n\n"
    "🗞️ News:\n"
    f"{news_text}\n\n"
    f"🧠 Market Sentiment: {sentiment}\n\n"
    f"📌 Summary:\n{summary}\n\n"
    "⚡ Live market update"
)

print(message)

telegram_url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

payload = urllib.parse.urlencode({
    "chat_id": CHAT_ID,
    "text": message
}).encode()

request = urllib.request.Request(telegram_url, data=payload)

with urllib.request.urlopen(request) as response:
    response.read()
    print("Message envoyé sur Telegram !")
