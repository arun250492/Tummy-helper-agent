import json
from pathlib import Path
from typing import Any, Dict, List, Optional


class FeedbackStore:
    def __init__(self, path: str = "feedback_data.json"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.feedback: List[Dict[str, Any]] = self._load()

    def _load(self) -> List[Dict[str, Any]]:
        if not self.path.exists():
            return []

        try:
            with self.path.open("r", encoding="utf-8") as handle:
                return json.load(handle)
        except json.JSONDecodeError:
            return []

    def save(self) -> None:
        with self.path.open("w", encoding="utf-8") as handle:
            json.dump(self.feedback, handle, indent=2, ensure_ascii=False)

    def add(self, record: Dict[str, Any]) -> None:
        self.feedback.append(record)
        self.save()

    def latest(self, count: int = 5) -> List[Dict[str, Any]]:
        return self.feedback[-count:]


class ALHFEngine:
    def __init__(self, store: FeedbackStore):
        self.store = store

    def ingest_feedback(
        self,
        recommendation_text: str,
        rating: int,
        liked_tags: Optional[List[str]] = None,
        disliked_tags: Optional[List[str]] = None,
        notes: Optional[str] = None,
    ) -> Dict[str, Any]:
        record = {
            "recommendation": recommendation_text,
            "rating": rating,
            "liked_tags": liked_tags or [],
            "disliked_tags": disliked_tags or [],
            "notes": notes or "",
        }
        self.store.add(record)
        return record

    def summarize_feedback(self) -> Dict[str, Any]:
        positive: List[str] = []
        negative: List[str] = []

        for item in self.store.feedback:
            if item["rating"] >= 4:
                positive.extend(item.get("liked_tags", []))
            else:
                negative.extend(item.get("disliked_tags", []))

        return {
            "positive_trends": sorted(set(positive)),
            "negative_trends": sorted(set(negative)),
            "total_records": len(self.store.feedback),
        }
