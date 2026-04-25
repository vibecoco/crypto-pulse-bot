import urllib.request
import urllib.parse
import json
import os
import time
import feedparser

ALERTS_FILE = "alerts.json"

def load_alerts():
    if not os.path.exists(ALERTS_FILE):
        return []

    with open(ALERTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_alerts(alerts):
    with open(ALERTS_FILE, "w", encoding="utf-8") as f:
        json.dump(alerts, f, indent=2)


def add_alert(alert_type, coin, value):
    alerts = load_alerts()

    alerts.append({
        "type": alert_type,
        "coin": coin.lower(),
        "value": float(value)
    })

    save_alerts(alerts)

def format_alerts():
    alerts = load_alerts()

    if not alerts:
        return " Aucune alerte active."

    lines = ["📌 Alertes actives :\n"]

    for index, alert in enumerate(alerts, start=1):
        coin = alert["coin"].upper()
        alert_type = alert["type"]
        value = alert["value"]

        if alert_type == "above":
            lines.append(f"{index}. {coin} au-dessus de ${value}")
        elif alert_type == "below":
            lines.append(f"{index}. {coin} sous ${value}")
        elif alert_type == "move":
            lines.append(f"{index}. {coin} mouvement ≥ {value}% / 24h")

    return "\n".join(lines)

def clear_alerts():
    save_alerts([])

def delete_alert(index):
    alerts = load_alerts()

    if index < 1 or index > len(alerts):
        return False

    alerts.pop(index - 1)
    save_alerts(alerts)
    return True

def check_alerts():
    alerts = load_alerts()

    if not alerts:
        return

    market = get_market_data()
    remaining_alerts = []

    for alert in alerts:
        coin = alert["coin"]
        alert_type = alert["type"]
        value = alert["value"]

        if coin not in market:
            remaining_alerts.append(alert)
            continue

        price = market[coin]["price"]
        change = market[coin]["change"]

        triggered = False
        message = ""

        if alert_type == "above" and price >= value:
            triggered = True
            message = f"🚨 Alerte déclenchée\n\n{coin.upper()} est au-dessus de ${value}\nPrix actuel : ${price}"

        elif alert_type == "below" and price <= value:
            triggered = True
            message = f"🚨 Alerte déclenchée\n\n{coin.upper()} est sous ${value}\nPrix actuel : ${price}"

        elif alert_type == "move" and abs(change) >= value:
            triggered = True
            message = f"🚨 Mouvement fort détecté\n\n{coin.upper()} bouge de {change:.2f}% sur 24h\nSeuil : {value}%"

        if triggered:
            alerts_chat_id = os.getenv("TELEGRAM_CHAT_ID")
            send_message(alerts_chat_id, message)
        else:
            remaining_alerts.append(alert)

    save_alerts(remaining_alerts)

from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TOKEN:
    raise ValueError("TELEGRAM_BOT_TOKEN manquant")

PORTFOLIO_FILE = "portfolio.json"

def load_portfolio():
    if not os.path.exists(PORTFOLIO_FILE):
        return []

    with open(PORTFOLIO_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_portfolio(portfolio):
    with open(PORTFOLIO_FILE, "w", encoding="utf-8") as f:
        json.dump(portfolio, f, indent=2)

def add_holding(coin, amount, buy_price):
    portfolio = load_portfolio()

    portfolio.append({
        "coin": coin.lower(),
        "amount": float(amount),
        "buy_price": float(buy_price)
    })

    save_portfolio(portfolio)

def remove_holding(index):
    portfolio = load_portfolio()

    if index < 1 or index > len(portfolio):
        return False

    portfolio.pop(index - 1)
    save_portfolio(portfolio)
    return True

WATCHLIST_FILE = "watchlist.json"

def load_watchlist():
    if not os.path.exists(WATCHLIST_FILE):
        return []

    with open(WATCHLIST_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_watchlist(watchlist):
    with open(WATCHLIST_FILE, "w", encoding="utf-8") as f:
        json.dump(watchlist, f, indent=2)


def add_watch(coin):
    watchlist = load_watchlist()
    coin = coin.lower()

    if coin not in watchlist:
        watchlist.append(coin)
        save_watchlist(watchlist)
        return True

    return False

def send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"

    payload = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text
    }).encode()

    request = urllib.request.Request(url, data=payload)

    with urllib.request.urlopen(request):
        pass


def get_prices():
    market = get_market_data()

    btc_price = market["btc"]["price"]
    btc_change = market["btc"]["change"]

    eth_price = market["eth"]["price"]
    eth_change = market["eth"]["change"]

    if btc_change > 0 and eth_change > 0:
        quick_read = "Market looks positive across major assets."
    elif btc_change < 0 and eth_change < 0:
        quick_read = "Market is defensive on major assets today."
    else:
        quick_read = "Mixed market: BTC and ETH are not moving in the same direction."

    return (
        "📈 CRYPTO PULSE — MARKET SNAPSHOT\n\n"
        "₿ BTC — Bitcoin\n"
        f"💵 ${btc_price:,.2f}\n"
        f"24h: {format_change(btc_change)}\n\n"
        "♦ ETH — Ethereum\n"
        f"💵 ${eth_price:,.2f}\n"
        f"24h: {format_change(eth_change)}\n\n"
        f"🧠 Quick read:\n{quick_read}\n\n"
        "🕒 Updated live\n"
        "Try: /movers /fear /news"
    )

def get_market_data():
    url = (
        "https://api.coingecko.com/api/v3/simple/price"
        "?ids=bitcoin,ethereum"
        "&vs_currencies=usd"
        "&include_24hr_change=true"
    )

    with urllib.request.urlopen(url) as response:
        data = json.loads(response.read().decode())

    return {
        "btc": {
            "price": data["bitcoin"]["usd"],
            "change": data["bitcoin"]["usd_24h_change"]
        },
        "eth": {
            "price": data["ethereum"]["usd"],
            "change": data["ethereum"]["usd_24h_change"]
        }
    }

def get_news():
    feed = feedparser.parse("https://www.coindesk.com/arc/outboundfeeds/rss/")

    titles = []

    for entry in feed.entries[:3]:
        titles.append(entry.title)

    news_text = "\n".join([f"📰 {title}" for title in titles])

    return f"🗞️ Crypto News\n\n{news_text}"


def handle_command(chat_id, text):
    if text == "/start":
        send_message(chat_id, "Bienvenue 👋\nTape /help")

    elif text == "/help":
        send_message(
            chat_id,
            "📌 Commandes :\n\n"
            "/prix — Voir les prix actuels\n"
            "/news — Voir les dernières news\n"
            "/alert — Créer une alerte\n"
            "/alerts — Voir les alertes actives\n"
            "/clearalerts — Supprimer toutes les alertes\n"
            "/deletealert ... — Supprimer l’alerte n°...\n"
            "/fear — Voir le sentiment global du marché\n"
            "/movers — Voir les plus fortes variations\n"
            "/addholding ... for ...  — Ajouter une position\n"
            "/portfolio — Voir la valeur du portefeuille\n"
            "/removeholding ... — Supprimer une position\n"
            "/addwatch ... — Ajouter un coin à la watchlist\n"
            "/watchlist — Voir la watchlist\n"
            "/removewatch ... — Retirer un coin de la watchlist\n"
            "/help — Afficher les commandes\n"
        )

    elif text == "/prix":
        send_message(chat_id, get_prices())

    elif text == "/news":
        send_message(chat_id, get_news())
    
    elif text.startswith("/alert "):
        parts = text.split()

        if len(parts) != 4:
            send_message(
                chat_id,
                "Format invalide.\n\n"
                "Exemples :\n"
                "/alert above btc 80000\n"
                "/alert below eth 2000\n"
                "/alert move btc 3"
            )
            return

        _, alert_type, coin, value = parts

        if alert_type not in ["above", "below", "move"]:
            send_message(chat_id, "Type invalide. Utilise : above, below ou move.")
            return

        if coin.lower() not in ["btc", "eth"]:
            send_message(chat_id, "Coin invalide. Pour l’instant : btc ou eth.")
            return

        try:
            float(value)
        except ValueError:
            send_message(chat_id, "Valeur invalide. Exemple : 80000 ou 3.")
            return

        add_alert(alert_type, coin, value)

        send_message(
            chat_id,
            f"✅ Alerte ajoutée : {coin.upper()} {alert_type} {value}"
        )
    
    elif text == "/alerts":
        send_message(chat_id, format_alerts())

    elif text == "/clearalerts":
        clear_alerts()
        send_message(chat_id, " Toutes les alertes ont été supprimées.")
    
    elif text.startswith("/deletealert"):
        parts = text.split()

        if len(parts) != 2:
            send_message(
                chat_id,
                "Format : /deletealert 2"
            )
            return

        try:
            index = int(parts[1])
        except ValueError:
            send_message(chat_id, "Le numéro doit être un chiffre.")
            return

        if delete_alert(index):
            send_message(chat_id, f" Alerte {index} supprimée.")
        else:
            send_message(chat_id, " Alerte introuvable.")

    elif text == "/fear":
        value, classification = get_fear_greed()

        send_message(
            chat_id,
            f"Fear & Greed Index : {value}\n{classification}"
        )

    elif text == "/movers":
        gainers, losers = get_movers()

        message = "🔥 CRYPTO PULSE — TOP MOVERS 24H\n\n"

        message += "🟢 Gainers\n"
        for i, coin in enumerate(gainers, start=1):
            message += f"{i}. {coin['name']}  +{coin['change']:.2f}%\n"

        message += "\n🔴 Losers\n"
        for i, coin in enumerate(losers, start=1):
            message += f"{i}. {coin['name']}  {coin['change']:.2f}%\n"

        message += "\n🕒 Updated live\n"
        message += "Try: /prix /fear /news"

        send_message(chat_id, message)

    elif text.startswith("/addholding"):
        parts = text.split()

        if len(parts) != 4:
            send_message(
                chat_id,
                "Format : /addholding btc 0.1 65000"
            )
            return

        _, coin, amount, buy_price = parts

        if coin.lower() not in ["btc", "eth"]:
            send_message(chat_id, "Coin invalide : btc ou eth.")
            return

        try:
            float(amount)
            float(buy_price)
        except ValueError:
            send_message(chat_id, "Montants invalides.")
            return

        add_holding(coin, amount, buy_price)

        send_message(
            chat_id,
            f"✅ Position ajoutée : {amount} {coin.upper()} @ ${buy_price}"
        )

    elif text == "/portfolio":
        send_message(chat_id, get_portfolio_value())

    elif text.startswith("/removeholding"):
        parts = text.split()

        if len(parts) != 2:
            send_message(chat_id, "Format : /removeholding 2")
            return

        try:
            index = int(parts[1])
        except ValueError:
            send_message(chat_id, "Le numéro doit être un chiffre.")
            return

        if remove_holding(index):
            send_message(chat_id, f" Position {index} supprimée.")
        else:
            send_message(chat_id, " Position introuvable.")
    
    elif text.startswith("/addwatch"):
        parts = text.split()

        if len(parts) != 2:
            send_message(chat_id, "Format : /addwatch btc")
            return

        _, coin = parts

        if coin.lower() not in ["btc", "eth"]:
            send_message(chat_id, "Coin invalide. Pour l’instant : btc ou eth.")
            return

        added = add_watch(coin)

        if added:
            send_message(chat_id, f" {coin.upper()} ajouté à la watchlist.")
        else:
            send_message(chat_id, f" {coin.upper()} est déjà dans la watchlist.")

    elif text == "/watchlist":
        send_message(chat_id, get_watchlist())

    elif text.startswith("/removewatch"):
        parts = text.split()

        if len(parts) != 2:
            send_message(chat_id, "Format : /removewatch btc")
            return

        _, coin = parts

        removed = remove_watch(coin)

        if removed:
            send_message(chat_id, f"{coin.upper()} retiré de la watchlist.")
        else:
            send_message(chat_id, f"{coin.upper()} n’est pas dans la watchlist.")

    else:
        send_message(chat_id, "Commande inconnue 🤔")

def format_change(change):
    if change > 2:
        return f"📈 +{change:.2f}% — strong momentum"
    elif change > 0:
        return f"🟢 +{change:.2f}% — slight rise"
    elif change > -2:
        return f"🟡 {change:.2f}% — slight pullback"
    else:
        return f"📉 {change:.2f}% — under pressure"

def get_updates(offset=None):
    url = f"https://api.telegram.org/bot{TOKEN}/getUpdates"

    if offset:
        url += f"?offset={offset}"

    with urllib.request.urlopen(url) as response:
        data = json.loads(response.read().decode())

    return data["result"]

def get_fear_greed():
    url = "https://api.alternative.me/fng/?limit=1"

    with urllib.request.urlopen(url) as response:
        data = json.loads(response.read().decode())

    item = data["data"][0]

    value = item["value"]
    classification = item["value_classification"]

    return value, classification

def get_movers():
    url = (
        "https://api.coingecko.com/api/v3/coins/markets"
        "?vs_currency=usd"
        "&order=market_cap_desc"
        "&per_page=20"
        "&page=1"
        "&sparkline=false"
        "&price_change_percentage=24h"
    )

    with urllib.request.urlopen(url) as response:
        data = json.loads(response.read().decode())

    coins = []

    for coin in data:
        name = coin["symbol"].upper()
        change = coin.get("price_change_percentage_24h_in_currency", 0)

        if change is None:
            change = 0

        coins.append({
            "name": name,
            "change": change
        })

    gainers = sorted(coins, key=lambda x: x["change"], reverse=True)[:3]
    losers = sorted(coins, key=lambda x: x["change"])[:3]

    return gainers, losers

def get_portfolio_value():
    portfolio = load_portfolio()

    if not portfolio:
        return "📭 Portfolio vide."

    prices = get_market_data()

    total_value = 0
    total_cost = 0

    lines = ["💼 CRYPTO PULSE — PORTFOLIO\n"]

    for i, item in enumerate(portfolio, start=1):
        coin = item["coin"]
        amount = item["amount"]
        buy_price = item.get("buy_price", 0)

        if coin not in prices:
            continue

        current_price = prices[coin]["price"]
        value = amount * current_price
        cost = amount * buy_price
        pnl = value - cost

        pnl_pct = 0
        if cost > 0:
            pnl_pct = (pnl / cost) * 100

        total_value += value
        total_cost += cost

        icon = f"{i}️⃣"

        if coin == "btc":
            label = "₿ BTC — Bitcoin"
        elif coin == "eth":
            label = "♦ ETH — Ethereum"
        else:
            label = coin.upper()

        pnl_icon = "🟢" if pnl >= 0 else "🔴"

        lines.append(
            f"{icon} {label}\n"
            f"Amount: {amount}\n"
            f"Value: ${value:,.2f}\n"
            f"PnL: {pnl_icon} ${pnl:,.2f} ({pnl_pct:.2f}%)\n"
        )

    total_pnl = total_value - total_cost
    total_pct = 0

    if total_cost > 0:
        total_pct = (total_pnl / total_cost) * 100

    total_icon = "🟢" if total_pnl >= 0 else "🔴"

    lines.append(
        f"💰 Total Value: ${total_value:,.2f}\n"
        f"📊 Global PnL: {total_icon} ${total_pnl:,.2f} ({total_pct:.2f}%)\n"
        f"🕒 Updated live"
    )

    return "\n".join(lines)

def get_watchlist():
    watchlist = load_watchlist()

    if not watchlist:
        return "📭 Watchlist vide."

    prices = get_market_data()
    lines = ["👀 CRYPTO PULSE — WATCHLIST\n"]

    for coin in watchlist:
        if coin not in prices:
            continue

        price = prices[coin]["price"]
        change = prices[coin]["change"]

        if coin == "btc":
            label = "₿ BTC — Bitcoin"
        elif coin == "eth":
            label = "♦ ETH — Ethereum"
        else:
            label = coin.upper()

        lines.append(
            f"{label}\n"
            f"💵 ${price:,.2f}\n"
            f"24h: {format_change(change)}\n"
        )

    lines.append("🕒 Updated live")

    return "\n".join(lines)

def remove_watch(coin):
    watchlist = load_watchlist()
    coin = coin.lower()

    if coin in watchlist:
        watchlist.remove(coin)
        save_watchlist(watchlist)
        return True

    return False

def main():
    print("Bot en écoute...")

    updates = get_updates()

    if updates:
        last_update_id = updates[-1]["update_id"] + 1
    else:
        last_update_id = None

    last_alert_check = 0

    while True:
        try:
            now = time.time()

            # On vérifie les alertes seulement toutes les 60 secondes
            # pour éviter de spammer l'API CoinGecko.
            if now - last_alert_check >= 60:
                check_alerts()
                last_alert_check = now

            # On garde l'écoute Telegram toutes les 3 secondes.
            updates = get_updates(last_update_id)

            for update in updates:
                update_id = update["update_id"]
                message = update.get("message", {})

                chat_id = message.get("chat", {}).get("id")
                text = message.get("text", "")

                if chat_id and text:
                    print("Commande :", text)
                    handle_command(chat_id, text)

                last_update_id = update_id + 1

        except Exception as e:
            print("Erreur :", e)

        time.sleep(3)


if __name__ == "__main__":
    main()
