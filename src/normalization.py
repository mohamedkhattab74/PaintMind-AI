"""Normalize explicit customer facts before catalog filtering and calculations."""
import re
import unicodedata
from .catalog import products

ALIASES = {
    'JOT-WON': ('Wonderwall', 'Fenomastic Wonderwall', 'فينوماستك وندروول', 'وندروول', 'وندروال'),
    'JOT-MPC': ('Majestic Pure Color', 'ماجستيك بيور كولور'),
    'JOT-JMAT': ('Jotashield Matt', 'جوتاشيلد مات'),
    'JOT-ETER': ('Jotashield Eterna', 'جوتاشيلد اترنا'),
    'JOT-CLM': ('Jotashield ColourLast Matt', 'جوتاشيلد كولور لاست مات'),
    'JOT-CX': ('Jotashield ColourXtreme', 'جوتاشيلد كولور اكستريم'),
}


def normalize(text):
    text = ''.join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in str(text).lower())
    text = re.sub(r'[\u064b-\u065f\u0670ـ]', '', text)
    text = text.translate(str.maketrans('أإآى', 'اااي'))
    return re.sub(r'\s+', ' ', text).strip()


def match_products(text):
    text = normalize(text)
    found = []
    for p in products():
        names = (p['name'], *ALIASES.get(p['product_id'], ()))
        if any(re.search(r'(?<!\w)' + re.escape(normalize(name)) + r'(?!\w)', text) for name in names):
            found.append(p['name'])
    return found


def explicit_facts(question, extracted):
    """Prefer explicit evidence and discard unsupported optional model guesses."""
    q = normalize(question)
    out = dict(extracted)
    if re.search(r'\bwarranty\b|ضمان', q):
        out['intent'] = 'question'
    elif re.search(r'\bcompare\b|قارن|مقارنة', q):
        out['intent'] = 'compare'
    elif re.search(r'\b(calculate|estimate|calculation)\b|احسب|احسبلي', q):
        out['intent'] = 'calculate'
    if re.search(r'(?<!\w)-\d', q):
        raise ValueError('Dimensions and quantities cannot be negative')
    names = match_products(q)
    if names:
        out['product_names'] = names
    else:
        # Keep unknown names only when the user actually wrote them.
        out['product_names'] = [n for n in (out.get('product_names') or [])
                                if isinstance(n, str) and normalize(n) in q
                                and normalize(n) not in {'paint', 'jotun', 'دهان', 'جوتن'}]
        unknown = re.search(r'\b(?:unknown|unlisted|unrecognized)\s+(?:paint|product)\b', q)
        if unknown:
            out['product_names'] = [unknown.group()]
    colors = {'beige': ('beige', 'بيج'), 'white': ('white', 'ابيض', 'ابيض'),
              'blue': ('blue', 'ازرق'), 'green': ('green', 'اخضر'), 'gray': ('gray', 'grey', 'رمادي'),
              'cream': ('cream', 'كريمي'), 'red': ('red', 'احمر')}
    out['color'] = next((color for color, words in colors.items()
                         if any(re.search(r'(?<!\w)' + re.escape(w) + r'(?!\w)', q) for w in words)), None)
    if re.search(r'\b(interior|bedroom|indoor|room)\b|اوضة|غرفة|داخلي', q):
        out['use'] = 'interior'
    elif re.search(r'\b(exterior|outdoor|facade)\b|خارجي|واجهه', q):
        out['use'] = 'exterior'
    else:
        out['use'] = None
    preference_text = q
    for p in products():
        for name in (p['name'], *ALIASES.get(p['product_id'], ())):
            preference_text = preference_text.replace(normalize(name), ' ')
    out['finish'] = next((f for f, pattern in [('matt', r'\bmatte?\b|مطفي'),
                        ('silk', r'\bsilky?\b|حريري'), ('gloss', r'\bgloss\b|لامع')]
                         if re.search(pattern, preference_text)), None)
    if re.search(r'not washable|غير قابل للغسيل', q):
        out['washable'] = False
    elif re.search(r'washable|قابل للغسيل|يتغسل|بيتغسل', q):
        out['washable'] = True
    else:
        out['washable'] = None
    if re.search(r'no (?:openings|doors|windows)|(?:opening(?: area)?|openings)\s*(?:is|=|of|:)?\s*(?:exactly\s*)?0\b|(?:مفيش|بدون|من غير)\s*(?:اي\s*)?فتحات', q):
        out['openings_m2'] = 0
    else:
        m = re.search(r'(?:opening(?: area)?|openings|فتحات)\s*(?:is|=|of|:|total|تساوي)?\s*(\d+(?:\.\d+)?)', q)
        if m:
            out['openings_m2'] = float(m.group(1))
    m = re.search(r'(?:budget|ميزانيتي|الميزانية|ميزانيه|ميزانية)(?:\s+(?:is|to|of|for|لحد|تبقى|الى|الي))?\s*[:=]?\s*(\d+(?:\.\d+)?)', q)
    if m:
        out['budget_egp'] = float(m.group(1))
    m = re.search(r'(\d+(?:\.\d+)?)\s*(?:by|x|×|في)\s*(\d+(?:\.\d+)?)', q)
    if m:
        out['length_m'], out['width_m'] = map(float, m.groups())
    for field, pattern in {
        'length_m': r'(\d+(?:\.\d+)?)\s*(?:meters?|metres?)\s*long',
        'width_m': r'(\d+(?:\.\d+)?)\s*(?:meters?|metres?)\s*wide',
        'height_m': r'(\d+(?:\.\d+)?)\s*(?:meters?|metres?)\s*(?:high|height)',
    }.items():
        m = re.search(pattern, q)
        if m:
            out[field] = float(m.group(1))
    m = re.search(r'(?:ارتفاع(?: الحوائط| الحيطان)?|ارتفاعها|height)\s*(?:لـ|ل|is|of)?\s*(\d+(?:\.\d+)?)', q)
    if m:
        out['height_m'] = float(m.group(1))
    m = re.search(r'\b(\d+)\s*[- ]?\s*(?:coats?|طبقات|وجه|وشوش|وش)\b', q)
    if m:
        out['coats'] = int(m.group(1))
    elif re.search(r'وشين|وجهين|two coats', q):
        out['coats'] = 2
    elif re.search(r'وش واحد|وجه واحد|one coat|only apply one coat', q):
        out['coats'] = 1
    else:
        out['coats'] = None
    if not re.search(r'\d|no (?:openings|doors|windows)|مفيش|بدون|من غير', q):
        for field in ('length_m', 'width_m', 'height_m', 'openings_m2', 'budget_egp'):
            out[field] = None
    return out


def merge_facts(previous, current, question):
    """Keep prior numeric facts unless the current turn supplies evidence for a change."""
    if not previous:
        return {k: v for k, v in current.items() if v is not None and v != []}
    q = normalize(question)
    evidence = {
        'length_m': r'\d\s*(?:by|x|×|في)\s*\d|\blong\b|طول',
        'width_m': r'\d\s*(?:by|x|×|في)\s*\d|\bwide\b|عرض',
        'height_m': r'\bhigh\b|height|ارتفاع|عالي',
        'openings_m2': r'opening|doors|windows|فتحات|ابواب|شبابيك',
        'budget_egp': r'budget|ميزاني',
        'coats': r'coat|وش|وجه|طبقات',
    }
    updates = {k: v for k, v in current.items() if v is not None and v != []
               and (k not in evidence or re.search(evidence[k], q))}
    return {**previous, **updates}
