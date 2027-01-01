"""Frozen evaluation cases. Do not use these to tune the normalizer."""
from stability_scenarios import base

CASES = [
    ('heldout 1', [('My room is 5 by 6 metres, height 3, no openings, two coats of Wonderwall, budget 4200 EGP.', base(5, 6, 3, 4200)),
                   ('Set the height to 2.6 metres', {'height_m': 2.6}), ('What is my current budget?', {})]),
    ('heldout 2', [('My bedroom is 3 by 7 metres, 2.8 metres high, no openings, one coat of Wonderwall, budget 2800 EGP.', base(3, 7, 2.8, 2800, 1)),
                   ('Increase budget by 250 EGP', {'budget_egp': 3050}), ('What are my current dimensions?', {})]),
    ('heldout 3', [('أوضة 5 في 7 متر وارتفاعها 3 متر، بدون فتحات، وش واحد من وندروول، الميزانية ٤٠٠٠ جنيه.', base(5, 7, 3, 4000, 1)),
                   ('غير العرض إلى 6 متر', {'width_m': 6}), ('قولي أبعاد الأوضة اللي فاكرها', {})]),
    ('heldout 4', [('عندي أوضة 3 في 6 متر وارتفاعها 2.5 متر، مفيش فتحات، وشين من وندروول، الميزانية ٣٥٠٠ جنيه.', base(3, 6, 2.5, 3500)),
                   ('قلل الميزانية بمقدار 200 جنيه', {'budget_egp': 3300}), ('الميزانية هتكفي؟', {})]),
    ('heldout 5', [('My bedroom is 6 by 8 metres, 3 metres high, no openings, two coats of Wonderwall, budget 6000 EGP.', base(6, 8, 3, 6000)),
                   ('Change height from 3 to 4 metres', {'height_m': 4}), ('What is my current budget?', {})]),
]
