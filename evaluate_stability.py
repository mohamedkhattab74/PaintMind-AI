"""Live Ollama regression checks. Each scenario runs once; results are saved incrementally."""
import json
from pathlib import Path
from src.chains import LocalOllamaLLM, respond
from src.memory import new_conversation, reset_conversation
from src.rag import build_index

BASE = '4 by 5 meter bedroom, 3 meters high, no openings, two coats of Wonderwall, budget 3000 EGP'
AR = 'أوضة ٤ في ٥ متر وارتفاع الحوائط ٣ متر، مفيش فتحات، عايز وشين بدهان فينوماستك وندروول، الميزانية ٣٠٠٠ جنيه'
EN_REPRO = 'I want to paint a bedroom that is 4 meters long, 5 meters wide, and 3 meters high. The opening area is exactly 0 square meters. I want two coats of Jotun Fenomastic Wonderwall. My budget is 3000 EGP. Calculate the required paint quantity, package sizes, estimated cost, and budget status.'
AR_REPRO = 'عندي أوضة نوم 4 في 5 متر وارتفاع الحوائط 3 متر، مفيش فتحات هنخصمها من المساحة، وعايز أدهن وشين بدهان جوتن قابل للغسيل. الميزانية 3000 جنيه. رشحلي منتج مناسب واحسبلي الكمية والتكلفة وعدد العبوات ووريني مصادر معلوماتك.'
# Expected outcomes are declared before execution. Steps share state only within a scenario.
SCENARIOS = [
    ('english original', [(EN_REPRO, {'area': 54, 'cost': 4250, 'product': 'Fenomastic Wonderwall', 'no_followup': True})]),
    ('arabic original', [(AR_REPRO, {'area': 54, 'cost': 4250, 'no_followup': True, 'language': 'ar'})]),
    ('explicit name', [('Calculate ' + BASE, {'product': 'Fenomastic Wonderwall', 'cost': 4250})]),
    ('comparison', [('Compare Fenomastic Wonderwall and Majestic Pure Color', {'comparison': True})]),
    ('quantity', [('Calculate ' + BASE, {'area': 54, 'litres': 108/7.6})]),
    ('cost', [('Estimate cost for ' + BASE, {'cost': 4250})]),
    ('insufficient budget', [(BASE, {'status': 'over budget', 'difference': 1250})]),
    ('sufficient budget', [(BASE.replace('3000', '5000'), {'status': 'within budget', 'difference': -750})]),
    ('zero openings', [(BASE, {'area': 54, 'openings': 0, 'no_followup': True})]),
    ('nonzero openings', [(BASE.replace('no openings', 'opening area 3'), {'area': 51})]),
    ('one coat', [(BASE.replace('two coats', 'one coat'), {'litres': 54/7.6})]),
    ('two coats', [(BASE, {'litres': 108/7.6})]),
    ('missing dimensions', [('Recommend washable interior paint', {'missing': True})]),
    ('invalid dimensions', [('Room 0 by 5 meters, 3 meters high, Wonderwall', {'error': True})]),
    ('unknown product', [('Calculate Unknown Paint with 4 by 5 meters and 3 meters high', {'no_products': True})]),
    ('unverified specifications', [('Calculate Majestic Pure Color for a 4 by 5 room, 3 meters high', {'unverified': True})]),
    ('english memory', [(BASE, {'area': 54}), ('Increase my budget to 5000 EGP', {'status': 'within budget', 'area': 54}), ('What if I only apply one coat?', {'litres': 54/7.6}), ('Change the room dimensions to 6 by 4 meters', {'area': 60})]),
    ('arabic memory', [(AR, {'area': 54}), ('زود الميزانية ٥٠٠٠ جنيه', {'status': 'within budget', 'area': 54}), ('لو وش واحد', {'litres': 54/7.6}), ('غير الأبعاد لـ ٦ في ٤ متر', {'area': 60})]),
    ('reset', [(BASE, {'area': 54}), ('RESET', {}), ('Recommend interior paint', {'missing': True})]),
    ('unsupported question', [('What is the warranty for Fenomastic Wonderwall?', {'no_followup': True})]),
    ('arabic digits', [('احسب فينوماستك وندروول لأوضة ٤ في ٥ متر ارتفاع ٣ متر، مفيش فتحات، وشين، الميزانية ٣٠٠٠ جنيه', {'area': 54, 'cost': 4250, 'language': 'ar'})]),
]


def check(result, expected):
    products = result.get('recommended_products', [])
    estimate = next((p['estimate'] for p in products if p.get('estimate') and 'conservative_l' in p['estimate']), {})
    actual = {'area': result.get('estimated_paintable_area_m2'), 'cost': estimate.get('estimated_cost_egp'),
              'litres': estimate.get('conservative_l'), 'status': estimate.get('budget_status'),
              'difference': estimate.get('budget_difference_egp'), 'openings': result.get('requirements', {}).get('openings_m2'),
              'language': result.get('language'), 'product': products[0]['name'] if products else None,
              'no_followup': not result.get('follow_up_question'), 'missing': bool(result.get('missing_information')),
              'no_products': not products, 'comparison': bool(result.get('comparison')),
              'unverified': any('note' in (p.get('estimate') or {}) for p in products), 'error': 'error' in result}
    failures = []
    for key, want in expected.items():
        got = actual.get(key)
        if isinstance(want, (float, int)) and not isinstance(want, bool) and isinstance(got, (float, int)):
            ok = abs(got - want) < 0.02
        else:
            ok = got == want
        if not ok:
            failures.append(f'{key}: expected {want!r}, got {got!r}')
    return failures


def main():
    store, model = build_index(save=False), LocalOllamaLLM()
    records = []
    path = Path('results/v1_1_live.json')
    initial_path = Path('results/v1_1_initial_partial.json')
    initial = json.loads(initial_path.read_text(encoding='utf8')) if initial_path.exists() else []
    previous_path = Path('results/v1_1_previous_run.json')
    previous = json.loads(previous_path.read_text(encoding='utf8')) if previous_path.exists() else []
    second_path = Path('results/v1_1_second_run.json')
    second = json.loads(second_path.read_text(encoding='utf8')) if second_path.exists() else []
    from collections import Counter
    prior = Counter((r['scenario'], r['question']) for r in initial + previous + second)
    seen = Counter()
    for name, steps in SCENARIOS:
        state = new_conversation()
        for question, expected in steps:
            if question == 'RESET':
                reset_conversation(state)
                continue
            try:
                result = respond(question, state, store, model)
            except Exception as exc:
                result = {'error': str(exc)}
            failures = check(result, expected)
            key = (name, question)
            seen[key] += 1
            records.append({'scenario': name, 'question': question, 'expected': expected, 'actual': result,
                            'passed': not failures, 'failure_reasons': failures,
                            'attempt': prior[key] + seen[key]})
            path.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
            print(name, 'PASS' if not failures else 'FAIL', flush=True)
    print(f'{sum(r["passed"] for r in records)}/{len(records)} steps passed')


if __name__ == '__main__':
    main()
