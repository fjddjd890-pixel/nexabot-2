import os
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "nexabot_verify_123")
PAGE_ACCESS_TOKEN = os.environ.get("PAGE_ACCESS_TOKEN", "")


def send_fb_message(recipient_id, text):
    if not PAGE_ACCESS_TOKEN:
        return
    url = "https://graph.facebook.com/v21.0/me/messages"
    params = {"access_token": PAGE_ACCESS_TOKEN}
    payload = {
        "recipient": {"id": recipient_id},
        "message": {"text": text},
    }
    requests.post(url, params=params, json=payload, timeout=15)


def build_reply(user_text):
    text = (user_text or "").strip()
    cmd = text.lower()

    if cmd in ["/start", "ابدأ", "ابدا", "مرحبا", "اهلا", "أهلا"]:
        return (
            "أهلًا بك في NexaBot\n"
            "البوت جاهز لخدمتك.\n\n"
            "اكتب (الأوامر) أو (/help) لعرض قائمة الأوامر المتاحة."
        )

    if cmd in ["/help", "مساعدة", "الأوامر", "الاوامر", "أوامر", "اوامر"]:
        return (
            "قائمة الأوامر:\n"
            "1. /start أو مرحبا — رسالة الترحيب\n"
            "2. /help أو الأوامر — عرض هذه القائمة\n"
            "3. /status أو الحالة — فحص حالة البوت\n"
            "4. /info — معلومات سريعة عن البوت"
        )

    if cmd in ["/status", "الحالة", "حالة", "/ping"]:
        return "الحالة: متصل ويعمل بكفاءة على السيرفر."

    if cmd in ["/info", "معلومات"]:
        return "NexaBot — نظام رد تلقائي ومعالجة أوامر مبني بـ Flask."

    return (
        f"تم استلام رسالتك: {text}\n"
        "لم أتعرف على هذا الأمر. اكتب (الأوامر) لمعرفة الأوامر المتاحة."
    )


@app.route("/", methods=["GET"])
def home():
    return "NexaBot is running!", 200


@app.route("/webhook", methods=["GET", "POST"])
def webhook():
    if request.method == "GET":
        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token")
        challenge = request.args.get("hub.challenge")
        if mode == "subscribe" and token == VERIFY_TOKEN:
            return challenge, 200
        return "Verification failed", 403

    data = request.get_json(silent=True) or {}

    if data.get("object") == "page":
        for entry in data.get("entry", []):
            for event in entry.get("messaging", []):
                sender_id = event.get("sender", {}).get("id")
                message = event.get("message", {})
                if sender_id and "text" in message and not message.get("is_echo"):
                    reply = build_reply(message["text"])
                    send_fb_message(sender_id, reply)
        return "EVENT_RECEIVED", 200

    incoming_text = data.get("text") or data.get("message")
    if incoming_text:
        return jsonify({"ok": True, "reply": build_reply(incoming_text)}), 200

    return jsonify({"ok": True, "status": "received"}), 200


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
