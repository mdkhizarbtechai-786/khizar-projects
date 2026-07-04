"""
AI Chatbot Web Application
---------------------------
Flask backend that powers a multi-turn, context-aware chat interface
backed by the Google Gemini API.

Key design points:
- Conversation history is kept server-side in the Flask session (signed,
  httpOnly cookie by default) so a page refresh doesn't lose context,
  and no chat content is exposed to client-side JS storage.
- Every response includes the model actually used, and basic timing,
  so the frontend can render a transparent message log.
"""

import os
import time
import uuid
from datetime import datetime

from flask import Flask, request, jsonify, session, render_template
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")

# How many prior turns (user+assistant pairs) to send back to the model.
# Keeps latency and token usage predictable on long-running conversations.
MAX_HISTORY_TURNS = 12

SYSTEM_PROMPT = (
    "You are a helpful, concise assistant embedded in a web chat product. "
    "Use the prior turns of the conversation for context. Keep answers "
    "clear and to the point unless the user asks for more detail."
)

# ---------------------------------------------------------------------------
# Gemini client
# ---------------------------------------------------------------------------

class GeminiProvider:
    name = "gemini"
    # gemini-1.5-* models were retired by Google in 2026. Use a currently
    # supported model — see https://ai.google.dev/gemini-api/docs/models
    default_model = "gemini-2.5-flash"

    def __init__(self):
        import google.generativeai as genai
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is not set")
        genai.configure(api_key=api_key)
        self.genai = genai

    def chat(self, history, model=None):
        model_name = model or self.default_model
        # Gemini uses "model" instead of "assistant" for prior turns.
        contents = []
        for m in history[:-1]:
            role = "model" if m["role"] == "assistant" else "user"
            contents.append({"role": role, "parts": [m["content"]]})

        gmodel = self.genai.GenerativeModel(
            model_name=model_name,
            system_instruction=SYSTEM_PROMPT,
        )
        convo = gmodel.start_chat(history=contents)
        last_user_message = history[-1]["content"]
        resp = convo.send_message(last_user_message)
        return resp.text.strip(), model_name


_provider_instance = None


def get_provider():
    global _provider_instance
    if _provider_instance is None:
        _provider_instance = GeminiProvider()
    return _provider_instance


# ---------------------------------------------------------------------------
# Session / conversation helpers
# ---------------------------------------------------------------------------

def get_conversation():
    if "conversation_id" not in session:
        session["conversation_id"] = str(uuid.uuid4())
        session["history"] = []
    return session["history"]


def save_conversation(history):
    # Trim to the last N turns (a "turn" = one user + one assistant message)
    max_messages = MAX_HISTORY_TURNS * 2
    session["history"] = history[-max_messages:]
    session.modified = True


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    get_conversation()  # ensures a session/conversation exists
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    model = data.get("model")

    if not user_message:
        return jsonify({"error": "Message cannot be empty."}), 400

    history = get_conversation()
    history.append({
        "role": "user",
        "content": user_message,
        "ts": datetime.utcnow().isoformat(),
    })

    started = time.time()
    try:
        provider = get_provider()
        # Only role/content are sent upstream; timestamps stay local.
        upstream_history = [{"role": m["role"], "content": m["content"]} for m in history]
        reply_text, used_model = provider.chat(upstream_history, model=model)
    except RuntimeError as e:
        # Missing API key or similar configuration issue.
        return jsonify({"error": str(e)}), 503
    except Exception as e:
        return jsonify({"error": f"Upstream provider error: {e}"}), 502

    latency_ms = int((time.time() - started) * 1000)

    assistant_msg = {
        "role": "assistant",
        "content": reply_text,
        "ts": datetime.utcnow().isoformat(),
        "provider": "gemini",
        "model": used_model,
        "latency_ms": latency_ms,
    }
    history.append(assistant_msg)
    save_conversation(history)

    return jsonify({
        "reply": assistant_msg,
        "conversation_id": session.get("conversation_id"),
        "turn_count": len(history) // 2,
    })


@app.route("/api/history", methods=["GET"])
def get_history():
    return jsonify({
        "conversation_id": session.get("conversation_id"),
        "history": get_conversation(),
    })


@app.route("/api/reset", methods=["POST"])
def reset():
    session["conversation_id"] = str(uuid.uuid4())
    session["history"] = []
    return jsonify({"status": "ok", "conversation_id": session["conversation_id"]})


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "providers_configured": {
            "gemini": bool(os.environ.get("GEMINI_API_KEY")),
        },
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
