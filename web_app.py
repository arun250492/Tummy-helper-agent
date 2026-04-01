import json
import os
import re
import urllib.parse
from typing import Dict, List, Optional

from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for

from feedback_loop import ALHFEngine, FeedbackStore
from food_agent import FoodRecommendationAgent

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-me-for-production")


def load_config(path: str) -> Dict[str, str]:
    if not os.path.exists(path):
        return {}

    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


config = load_config("config.json")


def valid_openai_key(key: Optional[str]) -> bool:
    return bool(isinstance(key, str) and key.startswith("sk-") and len(key) >= 40)


def get_openai_api_key() -> Optional[str]:
    env_key = os.getenv("OPENAI_API_KEY")
    if valid_openai_key(env_key):
        return env_key
    file_key = config.get("openai_api_key")
    if valid_openai_key(file_key):
        return file_key
    return None


def build_image_url(title: str) -> str:
    query = urllib.parse.quote_plus(title)
    return f"https://source.unsplash.com/featured/600x400/?{query},food"


def parse_recommendation_text(text: str) -> List[Dict[str, str]]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    items: List[Dict[str, str]] = []

    for line in lines:
        cleaned = re.sub(r"^[-*\d\.\)\s]+", "", line)
        if not cleaned:
            continue

        title, description = cleaned, ""
        if ":" in cleaned:
            parts = cleaned.split(":", 1)
            title = parts[0].strip()
            description = parts[1].strip()

        items.append({
            "title": title,
            "description": description,
            "image_url": build_image_url(title),
        })

    if not items:
        items.append({
            "title": "Suggested foods",
            "description": text,
            "image_url": build_image_url("healthy food"),
        })

    return items


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        openai_api_key = get_openai_api_key()
        if not openai_api_key:
            flash("OpenAI API key is missing or invalid. Set OPENAI_API_KEY or config.json.", "danger")
            return redirect(url_for("index"))

        profile = {
            "name": request.form.get("name", "Guest"),
            "taste": request.form.get("taste", "balanced"),
            "diet": request.form.get("diet", "regular"),
            "climate": request.form.get("climate", "moderate"),
            "region": request.form.get("region", config.get("region", "")),
            "health_focus": request.form.get("health_focus", "healthy options preferred"),
        }
        language = request.form.get("language", "English")

        agent = FoodRecommendationAgent(
            openai_api_key=openai_api_key,
            platform_name=config.get("platform_name"),
            platform_login=config.get("platform_login"),
            region=profile["region"],
        )

        feedback_store = FeedbackStore(path=config.get("feedback_file", "feedback_data.json"))
        alhf = ALHFEngine(feedback_store)

        profile = agent.adapt_profile(profile)
        result = agent.recommend_foods(profile, language=language)
        cards = parse_recommendation_text(result["recommendation"])

        return render_template(
            "results.html",
            profile=profile,
            language=language,
            result_text=result["recommendation"],
            cards=cards,
            model=result["model"],
            usage=result["usage"],
        )

    return render_template("index.html", config=config)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
