"""
Cheezious Chatbot — Flask Backend
Rule-based intent detection. State is passed back and forth
with the frontend as a `session` object on every request
(see static/index.html).
"""

from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__, static_folder="static", static_url_path="")

# ─────────────────────────────────────────────
# MENU DATA
# ─────────────────────────────────────────────
MENU = {
    "Pizza": [
        {"name": "Fajita Pizza (Medium)", "serves": "2-3", "price": 999},
        {"name": "Chicken Tikka Pizza (Large)", "serves": "4-5", "price": 1699},
        {"name": "Supreme Pizza (Large)", "serves": "4-5", "price": 1899},
    ],
    "Burgers": [
        {"name": "Zinger Burger", "serves": 1, "price": 450},
        {"name": "Cheezy Beef Burger", "serves": 1, "price": 520},
    ],
    "Deals": [
        {"name": "2 Person Deal", "serves": 2, "price": 1499},
        {"name": "4 Person Deal", "serves": 4, "price": 2799},
        {"name": "Family Deal (6 Person)", "serves": 6, "price": 3999},
    ],
    "Drinks": [
        {"name": "Soft Drink (1.5L)", "serves": "3-4", "price": 150},
        {"name": "Mineral Water", "serves": 1, "price": 60},
    ],
}

LOCATION_TEXT = "📍 We have branches across major cities! Tell me your city and I can point you to the nearest one."
TIMINGS_TEXT = "⏰ We're open daily from **12:00 PM to 1:00 AM**."


# ─────────────────────────────────────────────
# INTENT DETECTION
# ─────────────────────────────────────────────
import re


def _has_word(msg: str, words) -> bool:
    """True if any keyword/phrase appears as a whole word (not a substring
    hidden inside another word, e.g. 'hi' inside 'something')."""
    for w in words:
        if " " in w:
            if w in msg:
                return True
        elif re.search(rf"\b{re.escape(w)}\b", msg):
            return True
    return False


def detect_intent(message: str) -> str:
    msg = message.lower().strip()

    if _has_word(msg, ["hi", "hello", "hey", "salam", "assalam"]):
        return "greeting"
    if _has_word(msg, ["bye", "goodbye", "exit", "quit"]):
        return "bye"
    if _has_word(msg, ["menu", "food", "show menu"]):
        return "show_menu"
    if _has_word(msg, ["suggest", "best", "recommend"]):
        return "suggest"
    if _has_word(msg, ["order", "buy", "place order"]):
        return "order"
    if _has_word(msg, ["location", "located", "branch", "address", "where"]):
        return "location"
    if _has_word(msg, ["timing", "timings", "time", "open", "close", "hours"]):
        return "timings"
    if _has_word(msg, ["price", "prices", "cost", "rate"]):
        return "prices"
    if re.search(r"\b\d+\b", msg) or _has_word(msg, ["people", "person"]):
        return "people_count"

    return "unknown"


def suggest_for_people(count: int) -> str:
    if count <= 1:
        return "For 1 person, I'd suggest the **Zinger Burger** + a drink — quick and filling! 🍔"
    if count <= 2:
        return "For 2 people, the **2 Person Deal** (Rs. 1,499) is perfect! 🍕"
    if count <= 4:
        return "For 4 people, go for the **4 Person Deal** (Rs. 2,799) — great value! 🎉"
    return "For a bigger group, the **Family Deal (6 Person)** (Rs. 3,999) has you covered! 👨‍👩‍👧‍👦"


def extract_people_count(msg: str):
    for token in msg.replace(",", " ").split():
        if token.isdigit():
            return int(token)
    return None


# ─────────────────────────────────────────────
# ROUTES
# ─────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True) or {}
    message = (data.get("message") or "").strip()
    session = data.get("session") or {"stage": "ask_name", "name": "", "people_count": None}

    reply = ""
    menu_payload = None

    stage = session.get("stage", "ask_name")

    # STEP 1 — capture the user's name first
    if stage == "ask_name":
        name = message.strip().title()
        session["name"] = name
        session["stage"] = "chat"
        reply = (
            f"Nice to meet you, **{name}**! 🎉\n\n"
            "You can ask me to **show the menu**, get a **meal suggestion**, "
            "check **prices**, **timings**, or our **location**."
        )
        return jsonify({"reply": reply, "session": session})

    # STEP 2 — normal conversation
    intent = detect_intent(message)
    name = session.get("name", "")

    if intent == "greeting":
        reply = f"Hey {name}! 👋 What can I get started for you today?"

    elif intent == "show_menu":
        reply = "🍽️ Here's our full menu! Tap a category to browse:"
        menu_payload = MENU

    elif intent == "suggest":
        reply = "How many people are you ordering for? 😊"
        session["stage"] = "chat"  # stays in chat, next msg with a number triggers people_count

    elif intent == "people_count":
        count = extract_people_count(message)
        if count:
            session["people_count"] = count
            reply = suggest_for_people(count)
        else:
            reply = "Could you tell me the number of people? e.g. \"4 people\" 🙂"

    elif intent == "order":
        reply = (
            "Awesome! 🛒 To place an order, please call us at **042-111-CHEEZY** "
            "or use our website's order page. Would you like the menu again?"
        )

    elif intent == "location":
        reply = LOCATION_TEXT

    elif intent == "timings":
        reply = TIMINGS_TEXT

    elif intent == "prices":
        reply = "💰 Prices range from Rs. 150 (drinks) to Rs. 3,999 (Family Deal). Want the full menu?"
        menu_payload = MENU

    elif intent == "bye":
        reply = f"Thanks for stopping by, {name}! 👋 Have a cheezy day! 🍕"

    else:
        reply = "Sorry, I didn't quite catch that 🤔 — try **menu**, **suggest**, **prices**, **timings**, or **location**."

    result = {"reply": reply, "session": session}
    if menu_payload:
        result["menu"] = menu_payload
    return jsonify(result)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
