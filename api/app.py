from flask import Flask, render_template, request, jsonify
import requests

app = Flask(__name__)
# app = Flask(__name__, template_folder="../templates")


# Fetch live data from CoinGecko
def fetch_crypto_data():
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "ids": "bitcoin,ethereum,cardano",  # extend list if needed
        "order": "market_cap_desc",
        "per_page": 10,
        "page": 1,
        "sparkline": False
    }
    response = requests.get(url, params=params)
    data = response.json()

    crypto_db = {}
    for coin in data:
        crypto_db[coin["name"]] = {
            "price": coin["current_price"],
            "market_cap": coin["market_cap"],
            "price_change": coin["price_change_percentage_24h"],
            "symbol": coin["symbol"].upper()
        }
    return crypto_db


# Chatbot logic
def get_bot_response(user_query):
    user_query = user_query.lower()
    crypto_db = fetch_crypto_data()

    # Trending
    if "trending" in user_query or "up" in user_query:
        trending = [f"{coin} ({data['price_change']}%)"
                    for coin, data in crypto_db.items()
                    if data["price_change"] and data["price_change"] > 0]
        return "🚀 Trending coins today: " + ", ".join(trending) if trending else "No coins trending up right now."

    # Profitable (highest growth)
    if "profitable" in user_query or "growth" in user_query:
        recommend = max(crypto_db, key=lambda x: crypto_db[x]["price_change"] or 0)
        return f"💰 {recommend} ({crypto_db[recommend]['symbol']}) grew {crypto_db[recommend]['price_change']}% in the last 24h!"

    # Specific coin info
    for coin in crypto_db:
        if coin.lower() in user_query:
            data = crypto_db[coin]
            return (f"{coin} ({data['symbol']}) 📊\n"
                    f"Price: ${data['price']:,}\n"
                    f"Market Cap: ${data['market_cap']:,}\n"
                    f"24h Change: {data['price_change']}%")

    # Sustainability (manual rule)
    if "sustainable" in user_query or "eco" in user_query:
        return "🌱 Cardano (ADA) is considered more sustainable thanks to Proof-of-Stake!"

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
