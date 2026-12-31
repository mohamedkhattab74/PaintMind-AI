"""Capture original V1 model outputs before changing the pipeline."""
import json
from pathlib import Path
from pydantic import PrivateAttr
from src.chains import LocalOllamaLLM, respond
from src.memory import new_conversation
from src.rag import build_index

class RecordingModel(LocalOllamaLLM):
    _calls: list = PrivateAttr(default_factory=list)

    def _call(self, prompt, **kwargs):
        answer = super()._call(prompt, **kwargs)
        self._calls.append({"prompt": prompt, "output": answer})
        return answer

questions = [
    "I want to paint a bedroom that is 4 meters long, 5 meters wide, and 3 meters high. The opening area is exactly 0 square meters. I want two coats of Jotun Fenomastic Wonderwall. My budget is 3000 EGP. Calculate the required paint quantity, package sizes, estimated cost, and budget status.",
    "عندي أوضة نوم 4 في 5 متر وارتفاع الحوائط 3 متر، مفيش فتحات هنخصمها من المساحة، وعايز أدهن وشين بدهان جوتن قابل للغسيل. الميزانية 3000 جنيه. رشحلي منتج مناسب واحسبلي الكمية والتكلفة وعدد العبوات ووريني مصادر معلوماتك.",
]
if __name__ == "__main__":
    if Path('src/normalization.py').exists():
        raise SystemExit('Run a copy of this script in a detached v1.0.0 worktree to capture the original pipeline.')
    store = build_index(save=False)
    records = []
    for question in questions:
        model = RecordingModel()
        try:
            result = respond(question, new_conversation(), store, model)
        except Exception as exc:
            result = {"error": str(exc)}
        records.append({"question": question, "calls": model._calls, "result": result})
    Path("results/v1_reproduction.json").write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")
