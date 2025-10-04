from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)

# Fetch top 50 coins by market cap
def fetch_top_crypto_data():
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 50,
        "page": 1,
        "sparkline": False
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        return {}  # Return empty dict on failure

    crypto_db = {}
    for coin in data:
        name = coin["name"]
        crypto_db[name] = {
            "name": name,  # Added for consistency
            "price": coin["current_price"],
            "market_cap": coin["market_cap"],
            "price_change": coin["price_change_percentage_24h"],
            "symbol": coin["symbol"].upper()
        }
    return crypto_db

# Search for a coin by query (e.g., name or symbol) and fetch its data if found
def search_and_fetch_coin(user_query):
    search_url = "https://api.coingecko.com/api/v3/search"
    params = {"query": user_query}
    try:
        response = requests.get(search_url, params=params)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        return None

    if data.get("coins"):
        coin_id = data["coins"][0]["id"]  # Take the top match
        return fetch_single_coin_data(coin_id)
    return None

# Fetch data for a single coin by ID
def fetch_single_coin_data(coin_id):
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}"
    params = {
        "localization": False,
        "tickers": False,
        "market_data": True,
        "community_data": False,
        "developer_data": False,
        "sparkline": False
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException:
        return None

    if "market_data" in data:
        md = data["market_data"]
        return {
            "name": data.get("name", "Unknown"),
            "price": md.get("current_price", {}).get("usd"),
            "market_cap": md.get("market_cap", {}).get("usd"),
            "price_change": md.get("price_change_percentage_24h"),
            "symbol": data.get("symbol", "").upper()
        }
    return None

# Helper to format coin info as HTML for professional display
def format_coin_info(coin_data):
    name = coin_data.get("name", "Unknown")
    symbol = coin_data.get("symbol", "???")
    price = coin_data.get("price") if coin_data.get("price") is not None else "N/A"
    market_cap = coin_data.get("market_cap") if coin_data.get("market_cap") is not None else "N/A"
    price_change = coin_data.get("price_change") if coin_data.get("price_change") is not None else None
    change_str = "N/A"
    change_class = ""
    arrow = ""

    if price_change is not None:
        change_str = f"{price_change:.2f}%"
        if price_change > 0:
            change_class = "change-positive"
            arrow = "↑"
        elif price_change < 0:
            change_class = "change-negative"
            arrow = "↓"

    html = f"""
    <div class="coin-info">
        <div class="coin-header">{name} ({symbol}) 📊</div>
        <div class="data-row">
            <span class="data-label">Price:</span>
            <span class="data-value">${price:,}</span>
        </div>
        <div class="data-row">
            <span class="data-label">Market Cap:</span>
            <span class="data-value">${market_cap:,}</span>
        </div>
        <div class="data-row">
            <span class="data-label">24h Change:</span>
            <span class="data-value {change_class}">{change_str} {arrow}</span>
        </div>
    </div>
    """
    return html

# Helper to format trending as HTML
def format_trending(trending):
    if not trending:
        return "No coins trending up right now in the top 50."
    html = '<div class="trending-list">🚀 Trending coins today (top 50):<br>'
    for item in trending:
        parts = item.rsplit(' (', 1)
        coin = parts[0]
        change = parts[1][:-1] if len(parts) > 1 else "0%"
        change_val = float(change[:-1]) if change else 0
        change_class = "change-positive" if change_val > 0 else "change-negative" if change_val < 0 else ""
        arrow = "↑" if change_val > 0 else "↓" if change_val < 0 else ""
        html += f'{coin} <span class="{change_class}">({change} {arrow})</span>, '
    html = html.rstrip(', ') + '</div>'
    return html

# Helper to format profitable as HTML
def format_profitable(recommend, data):
    change = data.get("price_change")
    change_val = change if change is not None else 0
    change_str = f"{change:.2f}%" if change is not None else "N/A"
    change_class = "change-positive" if change_val > 0 else "change-negative" if change_val < 0 else ""
    arrow = "↑" if change_val > 0 else "↓" if change_val < 0 else ""
    html = f'<div class="profitable-info">💰 {recommend} ({data.get("symbol", "???")}) grew <span class="{change_class}">{change_str} {arrow}</span> in the last 24h (top gainer in top 50)!</div>'
    return html

# Chatbot logic
def get_bot_response(user_query):
    user_query_lower = user_query.lower()
    top_crypto_db = fetch_top_crypto_data()

    # Trending (positive 24h change in top 50)
    if "trending" in user_query_lower or "up" in user_query_lower:
        trending = [
            f"{coin} ({data['price_change']:.2f}%)"
            for coin, data in top_crypto_db.items()
            if data["price_change"] and data["price_change"] > 0
        ]
        return format_trending(trending)

    # Profitable (highest 24h growth in top 50)
    if "profitable" in user_query_lower or "growth" in user_query_lower:
        if top_crypto_db:
            recommend = max(top_crypto_db, key=lambda x: top_crypto_db[x]["price_change"] or 0)
            return format_profitable(recommend, top_crypto_db[recommend])
        return "Couldn't fetch top coins right now."

    # Specific coin info from top 50
    for coin, data in top_crypto_db.items():
        if coin.lower() in user_query_lower or data["symbol"].lower() in user_query_lower:
            return format_coin_info(data)

    # Sustainability (manual rule)
    if "sustainable" in user_query_lower or "eco" in user_query_lower:
        return "🌱 Cardano (ADA) is considered more sustainable thanks to Proof-of-Stake!"

    # If no match in top 50, try searching for any coin
    coin_data = search_and_fetch_coin(user_query)
    if coin_data:
        return format_coin_info(coin_data)

    return "🤖 I didn’t get that. Try: 'Which crypto is trending?', 'Tell me about Bitcoin', or 'Most profitable coin'."

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/get", methods=["POST"])
def get_response():
    user_message = request.form["msg"]
    bot_reply = get_bot_response(user_message)
    return jsonify({"response": bot_reply})

# 🚀 Start Flask server
if __name__ == "__main__":
    print("🔥 Flask app starting on http://127.0.0.1:5000")
    app.run(debug=True)