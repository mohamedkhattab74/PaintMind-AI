"""Record pipeline stages for the two public demonstration prompts using Ollama."""
import json
from pathlib import Path
from reproduce_v1 import questions
from src.chains import LocalOllamaLLM, respond
from src.memory import new_conversation
from src.rag import build_index


def main():
    store, model = build_index(save=False), LocalOllamaLLM()
    records = []
    for question in questions:
        trace = {'question': question}
        try:
            trace['result'] = respond(question, new_conversation(), store, model, trace=trace)
        except Exception as exc:
            trace['error'] = str(exc)
        records.append(trace)
    Path('results/v1_1_traces.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
