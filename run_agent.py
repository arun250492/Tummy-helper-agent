import argparse
import json
import os
import sys
from typing import Dict, Optional

from dotenv import load_dotenv
from food_agent import FoodRecommendationAgent
from feedback_loop import ALHFEngine, FeedbackStore


def load_config(path: str) -> Dict[str, str]:
    if not os.path.exists(path):
        return {}

    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def build_user_profile(args: argparse.Namespace, config: Dict[str, str]) -> Dict[str, str]:
    return {
        "name": args.name,
        "taste": args.taste,
        "diet": args.diet,
        "climate": args.climate,
        "region": args.region or config.get("region", ""),
        "health_focus": args.health_focus,
    }


def valid_openai_key(key: Optional[str]) -> bool:
    if not isinstance(key, str) or not key:
        return False
    if key.startswith("sk-") and len(key) >= 40 and "YOUR_OPE" not in key:
        return True
    return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the food recommendation agent")
    parser.add_argument("--name", default="Guest", help="User name")
    parser.add_argument("--taste", default="balanced", help="Taste profile, e.g. spicy, sweet, savory")
    parser.add_argument("--diet", default="regular", help="Dietary needs, e.g. vegetarian, high-protein")
    parser.add_argument("--climate", default="moderate", help="Local climate, e.g. humid, cold")
    parser.add_argument("--region", default="", help="User region or city")
    parser.add_argument("--language", default="English", help="Preferred response language")
    parser.add_argument("--health-focus", default="healthy options preferred", help="Health preference statement")
    parser.add_argument("--config", default="config.json", help="Path to configuration JSON")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_dotenv()
    config = load_config(args.config)

    env_key = os.getenv("OPENAI_API_KEY")
    good_env_key = env_key if valid_openai_key(env_key) else None
    if env_key and not good_env_key:
        print(
            "Warning: OPENAI_API_KEY is set but appears invalid. Falling back to config.json key.",
            file=sys.stderr,
        )

    openai_api_key = good_env_key or config.get("openai_api_key")
    api_key_source = "OPENAI_API_KEY environment" if good_env_key else "config.json"

    if not openai_api_key:
        raise RuntimeError("OpenAI API key is required via OPENAI_API_KEY or config.json")

    print(f"Using OpenAI API key from {api_key_source}.")

    user_profile = build_user_profile(args, config)
    agent = FoodRecommendationAgent(
        openai_api_key=openai_api_key,
        platform_name=config.get("platform_name"),
        platform_login=config.get("platform_login"),
        region=user_profile["region"],
    )

    feedback_store = FeedbackStore(path=config.get("feedback_file", "feedback_data.json"))
    alhf = ALHFEngine(feedback_store)

    user_profile = agent.adapt_profile(user_profile)
    result = agent.recommend_foods(user_profile, language=args.language)

    print("\n=== Food Recommendations ===\n")
    print(result["recommendation"])
    print("\n=== Agent Metadata ===\n")
    print(json.dumps({"model": result["model"], "usage": result["usage"]}, indent=2))

    print("\nPlease provide feedback so the agent can learn for next time.")
    rating = input("Rating 1-5: ").strip() or "3"
    liked = input("Liked tags (comma-separated): ").strip()
    disliked = input("Disliked tags (comma-separated): ").strip()
    notes = input("Notes: ").strip()

    feedback_record = alhf.ingest_feedback(
        recommendation_text=result["recommendation"],
        rating=int(rating),
        liked_tags=[tag.strip() for tag in liked.split(",") if tag.strip()],
        disliked_tags=[tag.strip() for tag in disliked.split(",") if tag.strip()],
        notes=notes,
    )

    agent.add_feedback(feedback_record)

    print("\nSaved feedback. Current preference summary:\n")
    print(json.dumps(alhf.summarize_feedback(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
