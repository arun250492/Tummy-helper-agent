import os
from typing import Any, Dict, List, Optional

from openai import OpenAI


class FoodRecommendationAgent:
    def __init__(
        self,
        openai_api_key: str,
        platform_name: Optional[str] = None,
        platform_login: Optional[Dict[str, str]] = None,
        region: Optional[str] = None,
    ):
        if not openai_api_key:
            raise ValueError("OpenAI API key is required")

        self.client = OpenAI(api_key=openai_api_key)
        self.platform_name = platform_name
        self.platform_login = platform_login or {}
        self.region = region
        self.feedback_history: List[Dict[str, Any]] = []

    def build_system_prompt(self) -> str:
        return (
            "You are a food recommendation assistant for food delivery customers. "
            "Suggest new dishes or combinations that suit the user's taste, climate, dietary needs, and regional preferences. "
            "Recommend healthy options when possible and explain why the suggestion is a good fit. "
            "If the user wants a regional language recommendation, provide a short phrase or title in that language while keeping the main guidance clear. "
            "Use the platform login details only for context and do not expose any secrets."
        )

    def build_user_prompt(
        self,
        user_profile: Dict[str, Any],
        language: str = "English",
        additional_context: Optional[str] = None,
    ) -> str:
        profile_lines = [
            f"Name: {user_profile.get('name', 'Unknown')}",
            f"Taste preferences: {user_profile.get('taste', 'balanced')}",
            f"Dietary needs: {user_profile.get('diet', 'none')}",
            f"Climate: {user_profile.get('climate', 'temperate')}",
            f"Region: {user_profile.get('region', self.region or 'unspecified')}",
            f"Health preference: {user_profile.get('health_focus', 'healthy options preferred')}",
        ]

        prompt = (
            "Provide 3 to 5 food recommendations with a short explanation for each. "
            "Mention why the dish fits the user's taste, health goals, and the current climate. "
            "If possible, include one healthy alternative or swap. "
            f"Use {language} for short regional labels or greetings if the user prefers that."
        )

        if additional_context:
            prompt += f"\nAdditional context: {additional_context}\n"

        prompt += "\nUser profile:\n" + "\n".join(profile_lines)
        prompt += "\nReturn the suggestions in a clear, readable format."
        return prompt

    def recommend_foods(
        self,
        user_profile: Dict[str, Any],
        language: str = "English",
        additional_context: Optional[str] = None,
    ) -> Dict[str, Any]:
        message_history = [
            {"role": "system", "content": self.build_system_prompt()},
            {
                "role": "user",
                "content": self.build_user_prompt(user_profile, language, additional_context),
            },
        ]

        response = self.client.responses.create(
            model="gpt-4o-mini",
            input=message_history,
            temperature=0.8,
            max_output_tokens=500,
        )

        text = ""
        if getattr(response, "output", None):
            first_block = response.output[0]
            content_items = getattr(first_block, "content", [])
            if content_items:
                first_content = content_items[0]
                if isinstance(first_content, dict):
                    text = first_content.get("text", "").strip()
                else:
                    text = getattr(first_content, "text", "").strip()

        return {
            "recommendation": text,
            "model": getattr(response, "model", "gpt-4o-mini"),
            "usage": getattr(response, "usage", {}),
        }

    def add_feedback(self, feedback: Dict[str, Any]) -> None:
        self.feedback_history.append(feedback)

    def adapt_profile(self, user_profile: Dict[str, Any]) -> Dict[str, Any]:
        if not self.feedback_history:
            return user_profile

        positive_tags: List[str] = []
        avoid_tags: List[str] = []

        for record in self.feedback_history:
            if record.get("rating", 0) >= 4:
                positive_tags.extend(record.get("liked_tags", []))
            else:
                avoid_tags.extend(record.get("disliked_tags", []))

        if positive_tags:
            user_profile["taste"] = ", ".join(sorted(set(positive_tags + [user_profile.get("taste", "")]))).strip(", ")
        if avoid_tags:
            user_profile["diet"] = f"Avoid {', '.join(sorted(set(avoid_tags)))}"

        return user_profile
