"""Optional, real local-model demonstration. Saves raw structured responses."""
import json
from datetime import datetime, timezone
from src.chains import LocalOllamaLLM, respond
from src.config import ROOT
from src.memory import new_conversation
from src.rag import build_index


def main():
    store = build_index(save=False)
    model = LocalOllamaLLM()
    conversations = [
        ["My bedroom is 4 x 5 metres and 3 metres high. I want washable paint and my budget is 3000 EGP.",
         "The openings total 3 square metres."],
        ["عندي أوضة 4 في 5 متر وارتفاعها 3 متر. عايز دهان قابل للغسيل وميزانيتي 3000 جنيه."]]
    records = []
    for questions in conversations:
        state = new_conversation()
        for question in questions:
            try:
                result = respond(question, state, store, model)
                records.append({"question": question, "status": "completed", "result": result})
            except Exception as exc:
                records.append({"question": question, "status": "error", "error": str(exc)})
                break
    output = {"run_at_utc": datetime.now(timezone.utc).isoformat(),
              "model": model.model_name, "type": "actual local model run", "cases": records}
    path = ROOT / "results" / "live_model_results.json"
    path.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
    print([(item["status"], item["question"][:35].encode("ascii", "backslashreplace").decode()) for item in records])
    print(path)


if __name__ == "__main__":
    main()
