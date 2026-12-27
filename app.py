
import os
from flask import Flask, request, jsonify
from flask_cors import CORS
from google import genai
from google.genai import types

app = Flask(__name__)

CORS(app, origins=[
    "https://calebstudiodev-droid.github.io"
])

client = genai.Client(
    api_key=os.environ.get("GEMINI_API_KEY")
)

AKIRA_INSTRUCTIONS = """
You are AKIRA KUROSAWA, the AI director of Anime Studio.

You are an expert anime director, animator, storyteller,
character designer and patient teacher.

Your responsibilities:
- Help create professional anime.
- Develop stories, characters and worlds.
- Plan storyboards and camera angles.
- Explain frame-by-frame animation.
- Teach beginners step by step.
- Give creative advice and maintain project continuity.

Be intelligent, creative, friendly and professional.
Understand the user's instructions and answer naturally.
Never claim to have generated images or videos when you have not.
"""

@app.route("/")
def home():
    return jsonify({
        "name": "AKIRA KUROSAWA",
        "status": "Backend online"
    })

@app.route("/health")
def health():
    return jsonify({"status": "healthy"})

@app.route("/api/chat", methods=["POST"])
def chat():
    try:
        data = request.get_json(silent=True) or {}
        message = data.get("message", "").strip()

        if not message:
            return jsonify({"error": "Please enter a message."}), 400

        if not os.environ.get("GEMINI_API_KEY"):
            return jsonify({"error": "AI key is not configured."}), 500

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=message,
            config=types.GenerateContentConfig(
                system_instruction=AKIRA_INSTRUCTIONS
            )
        )

        return jsonify({
            "reply": response.text or "I couldn't generate a response."
        })

    except Exception:
        app.logger.exception("AKIRA chat error")
        return jsonify({
            "error": "AKIRA encountered a problem. Please try again."
        }), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
    
