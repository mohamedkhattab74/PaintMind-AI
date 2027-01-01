"""Capture one real conversation using a separate checkout of the previous revision."""
import argparse
import json
import sys
from pathlib import Path
from stability_scenarios import ORIGINAL


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--checkout', required=True, type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.checkout.resolve()))
    from src.chains import LocalOllamaLLM, respond
    from src.memory import new_conversation
    from src.rag import build_index

    store, model, state = build_index(save=False), LocalOllamaLLM(), new_conversation()
    records, expected = [], {}
    for question, delta in ORIGINAL:
        expected = {**expected, **delta}
        trace = {}
        try:
            result = respond(question, state, store, model, trace=trace)
        except Exception as exc:
            result = {'error': str(exc)}
        records.append({'question': question, 'expected_state': expected,
                        'actual_state': dict(state['requirements']), 'result': result, 'trace': trace})
        Path('results/conversations_before_second_pass.json').write_text(
            json.dumps(records, ensure_ascii=False, indent=2), encoding='utf8')
        print('Captured turn', len(records), flush=True)


if __name__ == '__main__':
    main()
