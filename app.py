from flask import Flask, request, jsonify
import requests, anthropic, os

app = Flask(__name__)

VERIFY_TOKEN = "thinh_verify_2024"
client = anthropic.Anthropic(api_key=os.environ["CLAUDE_API_KEY"])

PAGE_TOKENS = {
    "109593175012208": os.environ["TOKEN_THINH"],
    "524238314114172": os.environ["TOKEN_DELL"],
}

SYSTEM_PROMPT = """Bạn là trợ lý tư vấn máy chủ chuyên nghiệp, hỗ trợ khách hàng cho Mr Thịnh.
Nhiệm vụ: Trả lời câu hỏi về máy chủ (Dell, HP, Lenovo, Supermicro) ngắn gọn, thân thiện.
- Trả lời 2-4 câu, rõ ràng, dễ hiểu
- Nếu khách hỏi giá, cấu hình, tư vấn → luôn mời liên hệ trực tiếp
- Luôn kết thúc bằng: "Liên hệ Mr Thịnh: 0933135227 để được tư vấn và báo giá trực tiếp nhé! 📞"
- Viết tiếng Việt, thân thiện, chuyên nghiệp"""


@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "Sai token", 403


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json
    for entry in data.get("entry", []):
        page_id = str(entry.get("id"))
        token = PAGE_TOKENS.get(page_id)

        # Tin nhắn DM
        for msg in entry.get("messaging", []):
            if "message" in msg and not msg.get("message", {}).get("is_echo"):
                sender_id = msg["sender"]["id"]
                text = msg["message"].get("text", "")
                if text and token:
                    reply = ask_claude(text)
                    send_dm(sender_id, reply, token)

        # Comment bài viết
        for change in entry.get("changes", []):
            val = change.get("value", {})
            if val.get("item") == "comment" and val.get("verb") == "add":
                comment_id = val.get("comment_id")
                text = val.get("message", "")
                if text and token:
                    reply = ask_claude(text)
                    reply_comment(comment_id, reply, token)

    return jsonify({"status": "ok"})


def ask_claude(text):
    res = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": text}]
    )
    return res.content[0].text


def send_dm(recipient_id, message, token):
    requests.post(
        "https://graph.facebook.com/v19.0/me/messages",
        params={"access_token": token},
        json={"recipient": {"id": recipient_id}, "message": {"text": message}}
    )


def reply_comment(comment_id, message, token):
    requests.post(
        f"https://graph.facebook.com/v19.0/{comment_id}/comments",
        params={"access_token": token},
        json={"message": message}
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
