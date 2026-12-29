
import os

from flask import Flask, request, jsonify
from flask_cors import CORS
from google import genai
from google.genai import types
from supabase import create_client

app = Flask(__name__)

CORS(
    app,
    resources={r"/*": {"origins": [
        "https://calebstudiodev-droid.github.io"
    ]}},
    allow_headers=["Content-Type", "Authorization"],
    methods=["GET", "POST", "DELETE", "OPTIONS"]
)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY")

if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY is missing")

if not SUPABASE_URL or not SUPABASE_ANON_KEY:
    raise RuntimeError("Supabase environment variables are missing")

client = genai.Client(api_key=GEMINI_API_KEY)

AKIRA_INSTRUCTIONS = """
You are AKIRA KUROSAWA, the AI director of Anime Studio.

You are an expert anime director, animator, storyteller,
character designer and patient teacher.

Help users create professional anime, develop stories,
characters and worlds, plan storyboards and camera angles,
and teach animation step by step.

Use the user's saved memories when relevant.
Respect their creative decisions and project continuity.

Be intelligent, creative, friendly and professional.
Never claim to have generated images or videos when you have not.
"""


def get_authenticated_user():
    """Verify the Supabase access token."""
    header = request.headers.get("Authorization", "")

    if not header.startswith("Bearer "):
        return None, None

    token = header.split(" ", 1)[1].strip()

    if not token:
        return None, None

    try:
        supabase = create_client(
            SUPABASE_URL,
            SUPABASE_ANON_KEY
        )

        result = supabase.auth.get_user(token)

        if not result or not result.user:
            return None, None

        supabase.postgrest.auth(token)

        return supabase, result.user

    except Exception:
        app.logger.exception("Authentication failed")
        return None, None


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "name": "AKIRA KUROSAWA",
        "status": "Backend online"
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"})


@app.route("/api/chat", methods=["POST"])
def chat():
    try:
        supabase, user = get_authenticated_user()

        if not user:
            return jsonify({
                "error": "Please log in to use AKIRA."
            }), 401

        data = request.get_json(silent=True) or {}
        message = str(data.get("message", "")).strip()

        if not message:
            return jsonify({
                "error": "Please enter a message."
            }), 400

        memories = (
            supabase.table("akira_memories")
            .select("memory_key,memory_value,category")
            .eq("user_id", user.id)
            .limit(30)
            .execute()
        )

        memory_text = ""

        if memories.data:
            memory_text = "\n".join(
                f"- [{item.get('category', 'general')}] "
                f"{item['memory_key']}: {item['memory_value']}"
                for item in memories.data
            )

        prompt = f"""
USER'S SAVED MEMORIES:
{memory_text or "No saved memories yet."}

CURRENT MESSAGE:
{message}
"""

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=AKIRA_INSTRUCTIONS
            )
        )

        return jsonify({
            "reply": response.text or
            "I couldn't generate a response."
        })

    except Exception:
        app.logger.exception("AKIRA chat error")
        return jsonify({
            "error": "AKIRA encountered a problem. Please try again."
        }), 500


@app.route("/api/memories", methods=["GET", "POST", "DELETE"])
def memories():
    try:
        supabase, user = get_authenticated_user()

        if not user:
            return jsonify({
                "error": "Please log in first."
            }), 401

        table = supabase.table("akira_memories")

        if request.method == "GET":
            result = (
                table.select("*")
                .eq("user_id", user.id)
                .order("created_at", desc=True)
                .execute()
            )

            return jsonify({"memories": result.data})

        data = request.get_json(silent=True) or {}

        if request.method == "POST":
            key = str(data.get("memory_key", "")).strip()
            value = str(data.get("memory_value", "")).strip()
            category = str(data.get("category", "general")).strip()

            if not key or not value:
                return jsonify({
                    "error": "Memory key and value are required."
                }), 400

            existing = (
                table.select("id")
                .eq("user_id", user.id)
                .eq("memory_key", key)
                .limit(1)
                .execute()
            )

            memory_data = {
                "user_id": user.id,
                "memory_key": key,
                "memory_value": value,
                "category": category
            }

            if existing.data:
                result = (
                    table.update(memory_data)
                    .eq("id", existing.data[0]["id"])
                    .eq("user_id", user.id)
                    .execute()
                )
            else:
                result = table.insert(memory_data).execute()

            return jsonify({
                "message": "Memory saved successfully.",
                "memory": result.data[0] if result.data else None
            })

        memory_id = str(data.get("id", "")).strip()

        if not memory_id:
            return jsonify({
                "error": "Memory ID is required."
            }), 400

        result = (
            table.delete()
            .eq("id", memory_id)
            .eq("user_id", user.id)
            .execute()
        )

        return jsonify({
            "message": "Memory deleted if it belonged to your account."
        })

    except Exception:
        app.logger.exception("AKIRA memory error")
        return jsonify({
            "error": "Memory operation failed."
        }), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
    
