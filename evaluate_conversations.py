"""Run all predefined conversations with the real local Ollama model."""
import argparse
import json
from pathlib import Path
from src.chains import LocalOllamaLLM, respond
from src.memory import new_conversation
from src.rag import build_index
from stability_scenarios import development_cases, ORIGINAL
from heldout_cases import CASES as HELDOUT


def reference(area, coats):
    """Independent enumeration for the three verified package sizes."""
    required = area * coats / 7.6
    limit = int(required) + 12
    options = [(a * 350 + b * 900 + c * 2650, a + 3*b + 10*c)
               for a in range(limit + 1) for b in range(limit // 3 + 1)
               for c in range(limit // 10 + 1) if a + 3*b + 10*c >= required]
    cost, purchased = min(options, key=lambda p: (p[0], p[1]))
    return {'optimistic_l': area * coats / 12.7, 'conservative_l': required,
            'estimated_cost_egp': cost, 'purchased_l': purchased}


def run_case(name, turns, store, model, repetition=1):
    state, expected, records = new_conversation(), {}, []
    for question, delta in turns:
        expected = {**expected, **delta}
        before = json.loads(json.dumps(state['requirements']))
        try:
            result = respond(question, state, store, model)
            failures = []
            if state['requirements'] != expected:
                failures.append('canonical state differs')
            if not delta and state['requirements'] != before:
                failures.append('read-only turn mutated state')
            if not delta:
                if not result.get('read_only') or result.get('recommended_products'):
                    failures.append('read-only answer contains recommendations or lacks read-only flag')
                if not result.get('message'):
                    failures.append('read-only answer is empty')
                if any(term in question.lower() for term in ('dimensions', 'أبعاد', 'ابعاد')):
                    for key in ('length_m', 'width_m', 'height_m', 'openings_m2', 'coats', 'budget_egp'):
                        if key in expected and f'{expected[key]:g}' not in result.get('message', ''):
                            failures.append(f'read-only answer omits {key}')
            if delta and all(k in expected for k in ('length_m', 'width_m', 'height_m', 'coats')):
                area = 2 * (expected['length_m'] + expected['width_m']) * expected['height_m'] - expected['openings_m2']
                actual_area = result.get('estimated_paintable_area_m2')
                if actual_area is None or abs(actual_area - area) > 1e-6:
                    failures.append('area differs')
                if expected['product_names'] == ['Fenomastic Wonderwall']:
                    estimate = next((r.get('estimate') for r in result.get('recommended_products', []) if r['name'] == 'Fenomastic Wonderwall'), None)
                    for key, value in reference(area, expected['coats']).items():
                        if not estimate or key not in estimate or abs(estimate[key] - value) > 1e-5:
                            failures.append(f'{key} differs or is missing')
                    if estimate and estimate.get('budget_difference_egp') != estimate.get('estimated_cost_egp', 0) - expected['budget_egp']:
                        failures.append('budget difference differs')
        except Exception as exc:
            result, failures = {'error': str(exc)}, ['exception: ' + str(exc)]
        records.append({'question': question, 'expected_state': expected, 'actual_state': dict(state['requirements']),
                        'result': result, 'passed': not failures, 'failures': failures})
    return {'name': name, 'repetition': repetition, 'turns': records}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--split', choices=['development', 'heldout', 'reliability'], required=True)
    parser.add_argument('--output-dir', type=Path, default=Path('results'))
    args = parser.parse_args()
    cases = development_cases() if args.split == 'development' else HELDOUT if args.split == 'heldout' else [('reported Arabic sequence', ORIGINAL)] * 3
    store, model = build_index(save=False), LocalOllamaLLM()
    results = []
    args.output_dir.mkdir(parents=True, exist_ok=True)
    path = args.output_dir / f'conversations_{args.split}.json'
    if path.exists():
        parser.error('Output already exists. Choose a new --output-dir to preserve earlier attempts.')
    for i, (name, turns) in enumerate(cases):
        results.append(run_case(name, turns, store, model, i + 1 if args.split == 'reliability' else 1))
        path.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding='utf8')
        print(name, sum(t['passed'] for t in results[-1]['turns']), '/', len(turns), flush=True)
    print('Passed turns', sum(t['passed'] for c in results for t in c['turns']), '/', sum(len(c['turns']) for c in results))


if __name__ == '__main__':
    main()
