"""Resolve explicit turn edits independently of model guesses."""
import re
from .normalization import normalize, explicit_facts, match_products

NUM = r'\d+(?:\.\d+)?'
WORDS = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6,
         'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10, 'أول': 1,
         'واحد': 1, 'واحدة': 1, 'واحده': 1, 'اتنين': 2, 'تنين': 2, 'اثنين': 2,
         'تلاتة': 3, 'تلاته': 3, 'تلات': 3, 'ثلاثة': 3, 'اربعة': 4, 'اربعه': 4,
         'خمسة': 5, 'خمسه': 5, 'ستة': 6, 'سته': 6, 'سبعة': 7, 'تمانية': 8,
         'تسعة': 9, 'عشرة': 10}


class ClarificationNeeded(ValueError):
    """A requested edit lacks enough information to apply safely."""


def number_text(text):
    q = normalize(text)
    q = re.sub(r'(?<!\w)(?:و)?(?:وشين|وجهين)(?!\w)', 'وش 2', q)
    values = {normalize(k): v for k, v in WORDS.items()}
    values.update({'zero': 0, 'eleven': 11, 'twelve': 12, 'twenty': 20, 'thirty': 30,
                   'fifty': 50, 'hundred': 100, 'thousand': 1000, 'الف': 1000, 'الاف': 1000,
                   'الفين': 2000, 'مئتين': 200, 'ميتين': 200, 'خمسمية': 500,
                   'مية': 100, 'مئة': 100, 'ثلاثمية': 300, 'تلاتمية': 300, 'صفر': 0})
    words = '|'.join(re.escape(k) for k in sorted(values, key=len, reverse=True))
    q = re.sub(r'(?<!\w)([لب])(?=(?:' + words + r')(?!\w))', r'\1 ', q)
    def convert(match):
        total = part = 0
        for token in match.group().split():
            token = token if token in values else token.removeprefix('و')
            value = values[token]
            if value == 100:
                part = (part or 1) * 100
            elif value == 1000:
                total += (part or 1) * 1000
                part = 0
            else:
                part += value
        return str(total + part)
    q = re.sub(r'(?<!\w)(?:' + words + r')(?:\s+(?:و?(?:' + words + r')))*(?!\w)', convert, q)
    q = re.sub(r'(\d+)\s*(?:ونص|و نصف|and a half)', r'\1.5', q)
    return q


def read_only_kind(text):
    q = normalize(text)
    change = re.search(r'\b(change|set|increase|decrease|make|update|instead|what if)\b|غير|زود|قلل|خلي|بدل|بدلا', q)
    if change:
        return None
    if re.search(r'تكفي|هتكفي|\b(enough|afford|within budget)\b', q):
        return 'budget'
    if re.search(r'\b(how many coats|number of coats)\b|كام (?:وش|وجه|طبقة)|عدد الطبقات', q) and not re.search(r'ابعاد|dimensions', q):
        return 'field:coats'
    if re.search(r"\b(?:what is|what's|what was) (?:my |the |our )?(?:current )?(height|length|width)\b", q):
        field = re.search(r'\b(height|length|width)\b', q).group(1)
        return 'field:' + field + '_m'
    if re.search(r'\b(remember|stored|current|recall)\b|فاكر|فاكره|فكرها|قولي|قوللي|ايه|كام', q):
        if re.search(r'dimension|room|height|length|width|opening|coat|product|ابعاد|اوضة|ارتفاع|فتحات|طبقات|منتج', q):
            return 'state'
        if re.search(r'budget|ميزاني', q):
            return 'budget_value'
    if re.search(r'\b(what are|what is|which)\b.*\b(dimensions|budget|coats|product|height|length|width)\b', q):
        return 'state'
    return None


def explicit_updates(text, previous=None):
    """Return only values stated in this turn. Ambiguous changes raise ValueError."""
    q = number_text(text)
    if re.search(r'(?<!\w)-\d', q):
        raise ValueError('Values cannot be negative')
    # In a replacement, the new value follows “to” or precedes “instead of”.
    if re.search(r'\bfrom\b|\sمن\s', q):
        q = re.sub(r'(?:\bfrom\b|\sمن\s).*?(?:\bto\b|\s(?:الى|الي)\s)', ' ', q, count=1)
    q = re.split(r'\b(?:instead of|rather than)\b|\s+بدل(?:ا)?\s+', q, maxsplit=1)[0]
    replacement = re.search(r'(?:\bfrom\b|من)\s*(' + NUM + r')\s*(?:\bto\b|الى|الي|لـ|ل)\s*(' + NUM + r')', q)
    if replacement:
        q = q[:replacement.start()] + replacement.group(2) + q[replacement.end():]
    updates = {}
    def capture(field, patterns):
        for pattern in patterns:
            m = re.search(pattern, q)
            if m:
                updates[field] = float(m.group(1))
                return
    pair = re.search(r'(' + NUM + r')\s*(?:m(?:eters?|etres?)?|متر)?\s*(?:by|x|×|في)\s*(' + NUM + r')', q)
    if pair:
        updates['length_m'], updates['width_m'] = map(float, pair.groups())
        third = re.match(r'\s*(?:by|x|×|في)\s*(' + NUM + r')', q[pair.end():])
        if third:
            updates['height_m'] = float(third.group(1))
    for field, labels in {'length_m': r'length|الطول|طولها', 'width_m': r'width|العرض|عرضها',
                          'height_m': r'height|wall height|ارتفاعها|ارتفاع الحوائط|ارتفاع الحيطان|ارتفاع|الارتفاع'}.items():
        capture(field, [r'(?:' + labels + r')\s*(?:is|to|of|=|:|لـ|ل|الى|الي)?\s*(' + NUM + r')',
                        r'(' + NUM + r')\s*(?:meters?|metres?|m|متر)\s*(?:' +
                        {'length_m': 'long', 'width_m': 'wide', 'height_m': 'high|height'}[field] + r')\b'])
    capture('budget_egp', [r'(?:budget|ميزانيتي|ميزانيتك|الميزانية|ميزانية)\s*(?:is|to|of|for|لـ|ل|الى|الي|=|:)?\s*(' + NUM + r')',
                           r'(?:ميزانيتي|الميزانية)\s*(' + NUM + r')'])
    delta = re.search(r'(?:\bby\b|بمقدار|بواقع)\s*(' + NUM + r')', q)
    if delta and re.search(r'budget|ميزاني', q) and re.search(r'increase|decrease|raise|reduce|زود|قلل|خفض', q):
        if not previous or previous.get('budget_egp') is None:
            raise ClarificationNeeded('A previous budget is needed for a relative change.')
        sign = -1 if re.search(r'decrease|reduce|قلل|خفض', q) else 1
        updates['budget_egp'] = previous['budget_egp'] + sign * float(delta.group(1))
    capture('openings_m2', [r'(?:opening area|openings|فتحات|مساحة الفتحات)\s*(?:is|to|total|=|:|لـ|ل|الى)?\s*(' + NUM + r')'])
    if re.search(r'no (?:openings|doors|windows)|(?:مفيش|بدون|من غير)\s*(?:اي\s*)?(?:فتحات|شبابيك|ابواب)', q):
        updates['openings_m2'] = 0
    capture('coats', [r'(' + NUM + r')\s*(?:coats?|طبقات|طبقة|وش|وجه)\b',
                      r'(?:coats?|طبقات الدهان|عدد الطبقات|طبقة|وش|وجه)\s*(?:is|to|=|:|الى|الي)?\s*(' + NUM + r')'])
    # Named products and preferences are explicit, never copied from model output.
    names = match_products(q)
    if names:
        updates['product_names'] = names
    facts = explicit_facts(text, {'product_names': []})
    for key in ('use', 'finish', 'color', 'washable'):
        if key == 'use' and previous and not re.search(r'\b(interior|exterior|indoor|outdoor|facade)\b|داخلي|خارجي|واجهه', q):
            continue
        if facts.get(key) is not None:
            updates[key] = facts[key]
    for key in ('length_m', 'width_m', 'height_m', 'budget_egp', 'openings_m2', 'coats'):
        if key in updates and (updates[key] < 0 or (key in ('length_m', 'width_m', 'height_m', 'coats') and updates[key] <= 0)):
            raise ValueError(f'{key} must be positive')
    if 'coats' in updates:
        if isinstance(updates['coats'], float) and not updates['coats'].is_integer():
            raise ValueError('Coats must be a whole number')
        updates['coats'] = int(updates['coats'])
    change = re.search(r'\b(change|set|increase|decrease|update)\b|غير|زود|قلل', q)
    if change and not updates and previous:
        raise ClarificationNeeded('Please specify the new value and the field to change.')
    return updates


def state_answer(state, kind, arabic):
    r = state.get('requirements', {})
    if not r:
        return 'لسه مفيش بيانات محفوظة.' if arabic else 'No room details have been saved yet.'
    labels = [('length_m', 'الطول', 'Length', 'm'), ('width_m', 'العرض', 'Width', 'm'),
              ('height_m', 'الارتفاع', 'Height', 'm'), ('openings_m2', 'الفتحات', 'Openings', 'm²'),
              ('coats', 'الطبقات', 'Coats', ''), ('budget_egp', 'الميزانية', 'Budget', 'EGP')]
    if kind == 'budget_value':
        labels = [labels[-1]]
    elif kind.startswith('field:'):
        labels = [label for label in labels if label[0] == kind.split(':', 1)[1]]
    arabic_units = {'m': 'م', 'm²': 'م²', 'EGP': 'جنيه', '': ''}
    parts = [f"{ar if arabic else en}: {r[key]:g} {arabic_units[unit] if arabic else unit}".strip()
             for key, ar, en, unit in labels if r.get(key) is not None]
    if kind != 'budget_value' and not kind.startswith('field:') and r.get('product_names'):
        parts.append(('المنتج: ' if arabic else 'Product: ') + ', '.join(r['product_names']))
    return ' · '.join(parts) or ('لا توجد قيم محفوظة.' if arabic else 'No matching details are saved.')


def budget_message(estimate, arabic):
    cost = estimate.get('estimated_cost_egp') if estimate else None
    difference = estimate.get('budget_difference_egp') if estimate else None
    if cost is None or difference is None:
        return 'محتاجين ميزانية وتكلفة موثّقة للحساب.' if arabic else 'A budget and an available estimate are needed.'
    if arabic:
        status = (f'الميزانية مش كفاية، ناقصك {difference:g} جنيه' if difference > 0
                  else f'الميزانية تكفي، هيتبقى {abs(difference):g} جنيه')
        return f'التكلفة التقديرية التجريبية {cost:g} جنيه. {status}.'
    status = (f'Over budget by {difference:g} EGP' if difference > 0
              else f'{abs(difference):g} EGP remaining')
    return f'Synthetic estimated cost is {cost:g} EGP. {status}.'
