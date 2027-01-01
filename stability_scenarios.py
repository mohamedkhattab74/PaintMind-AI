"""Predefined development conversations and independent expected state changes."""
W = 'Fenomastic Wonderwall'
M = 'Majestic Pure Color'


def base(l=4, w=5, h=3, budget=3000, coats=2):
    return dict(length_m=l, width_m=w, height_m=h, openings_m2=0,
                budget_egp=budget, coats=coats, use='interior', product_names=[W])


ORIGINAL = [
    ('عندي أوضة 4 متر في 5 متر وارتفاعها 3 متر، مفيش شبابيك أو أبواب هنخصم مساحتها. عايز أدهن وشين من جوتن Fenomastic Wonderwall، وميزانيتي 3000 جنيه. احسبلي كمية الدهان والعبوات والتكلفة وقولي الميزانية تكفي ولا لأ.', base()),
    ('طب لو زودت الميزانية لـ5000 جنيه، هل كده هتكفي؟', {'budget_egp': 5000}),
    ('طب لو هدهن وش واحد بدل وشين، هحتاج كام لتر وكام عبوة وهتكلفني كام؟', {'coats': 1}),
    ('غير عدد طبقات الدهان إلى طبقة واحدة فقط (1 coat) وأعد حساب الكمية والعبوات والتكلفة مع الاحتفاظ بباقي البيانات السابقة.', {'coats': 1}),
    ('طب خلي الأوضة 6 متر في 4 متر بدل المقاسات القديمة، والارتفاع زي ما هو. احسبلي من جديد.', {'length_m': 6, 'width_m': 4}),
    ('قولي أبعاد الأوضة الحالية اللي انت فاكرها: الطول والعرض والارتفاع ومساحة الفتحات وعدد طبقات الدهان والميزانية.', {}),
]

# Each row supplies its own follow-up wording and expected change.
EDITS = [
    ('Increase my budget to 4700 EGP', {'budget_egp': 4700}),
    ('Reduce the budget to 2100 EGP', {'budget_egp': 2100}),
    ('Make it one coat instead of two', {'coats': 1}),
    ('Change the room to 7 by 3, keep the height', {'length_m': 7, 'width_m': 3}),
    ('Change only the height to 2.7 metres', {'height_m': 2.7}),
    ('Set the width to 6 metres', {'width_m': 6}),
    ('Set openings to 4 square metres', {'openings_m2': 4}),
    ('Increase budget by 600 EGP', {'budget_egp': 3600}),
    ('Decrease budget by 400 EGP', {'budget_egp': 2600}),
    ('Switch to Majestic Pure Color', {'product_names': [M]}),
    ('زود الميزانية لـ 5200 جنيه', {'budget_egp': 5200}),
    ('قلل الميزانية لـ 2200 جنيه', {'budget_egp': 2200}),
    ('خلي الدهان وش واحد بدل وشين', {'coats': 1}),
    ('غير الأوضة ل 8 في 4 متر والارتفاع زي ما هو', {'length_m': 8, 'width_m': 4}),
    ('غير الارتفاع إلى 2.8 متر', {'height_m': 2.8}),
    ('خلي العرض 7 متر', {'width_m': 7}),
    ('مساحة الفتحات 3 متر مربع', {'openings_m2': 3}),
    ('زود الميزانية بمقدار 700 جنيه', {'budget_egp': 3700}),
    ('قلل الميزانية بمقدار 500 جنيه', {'budget_egp': 2500}),
    ('اختار ماجستيك بيور كولور بدل المنتج القديم', {'product_names': [M]}),
]


def development_cases():
    cases = [('reported Arabic sequence', ORIGINAL)]
    for i, (edit, delta) in enumerate(EDITS):
        l, w, h = 3 + i % 4, 4 + i % 3, 2.5 + (i % 3) * 0.5
        initial = base(l, w, h)
        if i < 10:
            prompt = f'My bedroom is {l} by {w} metres, height {h} metres, no openings, two coats of Wonderwall, budget 3000 EGP.'
            question = 'What are my current room dimensions and budget?'
        else:
            prompt = f'عندي أوضة {l} في {w} متر وارتفاعها {h} متر، مفيش فتحات، وشين من وندروول، الميزانية ٣٠٠٠ جنيه.'
            question = 'قولي أبعاد الأوضة والميزانية اللي فاكرها.'
        cases.append((f'development {i + 1:02}', [(prompt, initial), (edit, delta), (question, {})]))
    return cases
