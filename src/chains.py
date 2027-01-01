"""Two taught prompt chains around deterministic retrieval and calculations."""
import json
from langchain_core.language_models.llms import LLM
from langchain_core.prompts import PromptTemplate
from langchain_classic.chains import LLMChain
from pydantic import PrivateAttr
from .catalog import demo_prices, products
from .memory import remember
from .prompts import EXTRACT_TEMPLATE, ANSWER_TEMPLATE
from .schemas import (ANSWER_PARSER,
                      validate_extraction, validate_answer, parse_extraction)
from .tools import (gross_wall_area, net_wall_area, quantity_range,
                    package_plan, budget_status, compare_products)
from .rag import retrieve
from .config import GENERATION_MODEL, OLLAMA_MODEL, OLLAMA_ENDPOINT
from .normalization import explicit_facts, merge_facts, normalize
from .conversation import ClarificationNeeded, explicit_updates, read_only_kind, state_answer, budget_message
import re


def is_arabic(text):
    return bool(re.search(r'[\u0600-\u06ff]', text))


def follow_up(question, missing, candidates, requirements):
    if not missing:
        return None
    if is_arabic(question):
        labels = {'length_m': 'الطول', 'width_m': 'العرض', 'height_m': 'ارتفاع الحوائط'}
        return 'ممكن تقولّي ' + ' و'.join(labels[key] for key in missing) + ' بالمتر؟'
    labels = {'length_m': 'length', 'width_m': 'width', 'height_m': 'wall height'}
    return 'What is the ' + ', '.join(labels[key] for key in missing) + ' in metres?'


class LocalTransformersLLM(LLM):
    model_name: str = GENERATION_MODEL
    max_new_tokens: int = 450
    _generator: object = PrivateAttr(default=None)

    @property
    def _llm_type(self):
        return "local_transformers"

    def _call(self, prompt, stop=None, run_manager=None, **kwargs):
        if self._generator is None:
            from transformers import pipeline
            self._generator = pipeline("text-generation", model=self.model_name, device=-1)
        tokenizer = self._generator.tokenizer
        text = tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}], tokenize=False, add_generation_prompt=True)
        result = self._generator(text, max_new_tokens=self.max_new_tokens,
                                 do_sample=False, return_full_text=False)[0]["generated_text"]
        return result.strip()


class LocalOllamaLLM(LLM):
    """Local model adapter for the taught PromptTemplate/LLMChain workflow."""
    model_name: str = OLLAMA_MODEL
    endpoint: str = OLLAMA_ENDPOINT

    @property
    def _llm_type(self):
        return "local_ollama"

    def _call(self, prompt, stop=None, run_manager=None, **kwargs):
        import requests
        try:
            response = requests.post(self.endpoint, json={
                "model": self.model_name, "prompt": prompt, "stream": False,
                "format": "json", "think": False,
                "options": {"temperature": 0, "num_predict": 300}}, timeout=180)
            response.raise_for_status()
            return response.json()["response"].strip()
        except (requests.RequestException, KeyError, ValueError) as exc:
            raise RuntimeError(f"Local Ollama model unavailable: {exc}") from exc


def make_chains(llm):
    extraction = LLMChain(llm=llm, prompt=PromptTemplate.from_template(EXTRACT_TEMPLATE))
    answer = LLMChain(llm=llm, prompt=PromptTemplate.from_template(ANSWER_TEMPLATE))
    return extraction, answer


def _candidate_products(documents, requirements):
    ids = {doc.metadata.get("product_id") for doc in documents}
    matches = []
    names = requirements.get("product_names") or []
    for product in products():
        explicitly_named = product["name"] in names
        if explicitly_named:
            matches.append(product)
            continue
        if product["product_id"] not in ids:
            continue
        if requirements.get("use") and product["use"] != requirements["use"]:
            continue
        if requirements.get("washable") is True and product["washable"] != "yes":
            continue
        if requirements.get("finish") and requirements["finish"].lower() not in product["finish"].lower():
            continue
        if names and not any(name.lower() in product["name"].lower() for name in names):
            continue
        matches.append(product)
    return matches[:3]


def _estimate(product, requirements, area):
    if area is None:
        return None
    if product["product_id"] != "JOT-WON":
        return {"note": "Verified m²/L coverage or Egypt package sizes unavailable"}
    coats = requirements.get("coats") or int(product["coats"])
    quantity = quantity_range(area, coats, product["coverage_min_m2_per_l"],
                              product["coverage_max_m2_per_l"])
    sizes = [float(item) for item in product["packages_l"].split(";")]
    prices = {float(row["package_l"]): float(row["price_egp"])
              for row in demo_prices() if row["product_id"] == product["product_id"]}
    plan = package_plan(quantity["conservative_l"], sizes, prices)
    budget = requirements.get("budget_egp")
    plan["budget_status"] = budget_status(plan["estimated_cost_egp"], budget)
    plan["budget_difference_egp"] = None if budget is None else plan["estimated_cost_egp"] - budget
    plan["coats"] = coats
    return {**quantity, **plan}


def respond(question, state, store, llm, trace=None):
    """Return a validated, source-bound response; raise clear errors to the UI."""
    extraction_chain, answer_chain = make_chains(llm)
    history = [item for item in state["history"][-6:] if item["role"] == "user"]
    try:
        raw = extraction_chain.predict(history=json.dumps(history, ensure_ascii=False), question=question)
        parsed = parse_extraction(raw)
        # The model classifies the turn, but customer values come from explicit edits.
        parsed.update({key: None for key in ('length_m', 'width_m', 'height_m', 'openings_m2', 'budget_egp', 'coats')})
        current = validate_extraction(explicit_facts(question, parsed))
        if trace is not None:
            trace.update(raw_extraction=raw, normalized_extraction=dict(current))
    except Exception as exc:
        raise ValueError(f"Could not parse customer requirements: {exc}") from exc
    previous = dict(state['requirements'])
    previous.pop('intent', None)
    kind = read_only_kind(question)
    if kind and re.search(r'\b(calculate|estimate|compute)\b|احسب', normalize(question)):
        kind = None
    if kind:
        ar = is_arabic(question)
        message = state_answer(state, kind, ar)
        if kind == 'budget':
            named = previous.get('product_names') or []
            product = next((p for p in products() if p['name'] in named), None)
            if product and all(previous.get(k) is not None for k in ('length_m', 'width_m', 'height_m')):
                area = net_wall_area(gross_wall_area(previous['length_m'], previous['width_m'], previous['height_m']), previous.get('openings_m2', 0))
                message = budget_message(_estimate(product, previous, area), ar)
        result = {'customer_intent': 'question', 'language': 'ar' if ar else 'en', 'message': message,
                  'requirements': dict(state['requirements']), 'recommended_products': [],
                  'retrieved_references': [], 'read_only': True, 'follow_up_question': None}
        remember(state, 'user', question)
        remember(state, 'assistant', json.dumps(result, ensure_ascii=False))
        if trace is not None:
            trace.update(read_only=True, requirements=result['requirements'])
        return result
    try:
        updates = explicit_updates(question, previous)
    except ClarificationNeeded:
        ar = is_arabic(question)
        result = {'customer_intent': 'question', 'language': 'ar' if ar else 'en',
                  'message': ('ممكن تحدد القيمة الجديدة والبيان اللي عايز تغيره؟' if ar else
                              'Which field should change, and what is its new value?'),
                  'requirements': dict(state['requirements']), 'recommended_products': [],
                  'retrieved_references': [], 'read_only': True, 'follow_up_question': None}
        remember(state, 'user', question)
        remember(state, 'assistant', json.dumps(result, ensure_ascii=False))
        return result
    # Preserve an explicitly named unknown product so it cannot match unrelated records.
    if not updates.get('product_names') and current.get('product_names'):
        updates['product_names'] = current['product_names']
    requirements = {**previous, **updates}
    explanation = bool(re.search(r'\b(why|explain)\b|ليه|ليش|اشرح|وضح', normalize(question)))
    if updates and (any(k in updates for k in ('length_m', 'width_m', 'height_m', 'coats', 'budget_egp', 'openings_m2'))):
        current['intent'] = 'calculate'
    elif explanation:
        current['intent'] = 'question'
    elif re.search(r'\bcompare\b|قارن|مقارنة', normalize(question)):
        current['intent'] = 'compare'
    elif updates.get('product_names') and re.search(r'\b(select|switch|use|choose|recommend)\b|اختار|استخدم|خلي|رشح', normalize(question)):
        current['intent'] = 'recommend'
    needs_area = current['intent'] in ('calculate', 'recommend')
    missing = [key for key in ("length_m", "width_m", "height_m") if requirements.get(key) is None] if needs_area else []
    assumptions = []
    area = None
    if needs_area and not missing:
        gross = gross_wall_area(requirements["length_m"], requirements["width_m"], requirements["height_m"])
        openings = requirements.get("openings_m2")
        if openings is None:
            openings = 0
            assumptions.append("Opening area assumed 0 m²; supply door/window dimensions for a better estimate")
        area = net_wall_area(gross, openings)
    documents = retrieve(store, question + " " + json.dumps(requirements, ensure_ascii=False), k=6)
    # An explicitly named catalog item remains available even if semantic search misses it.
    named = set(requirements.get("product_names") or [])
    if named:
        from .rag import load_documents
        present = {d.metadata.get("product_id") for d in documents}
        documents += [d for d in load_documents() if d.metadata.get("product_id") not in present
                      and any(p["name"] in named and p["product_id"] == d.metadata.get("product_id")
                              for p in products())]
    candidates = _candidate_products(documents, requirements)
    if trace is not None:
        trace.update(requirements=dict(requirements), retrieved_ids=[d.metadata.get('product_id') or d.metadata.get('source') for d in documents],
                     candidate_ids=[p['product_id'] for p in candidates], missing=missing)
    recommendations = []
    for product in candidates:
        recommendations.append({"product_id": product["product_id"], "name": product["name"],
                                "use": product["use"], "finish": product["finish"],
                                "source_url": product["source_url"],
                                "estimate": _estimate(product, requirements, area)})
    conflicts = []
    for product in candidates:
        if requirements.get("use") and product["use"] != requirements["use"]:
            conflicts.append(f"{product['name']} is for {product['use']} use")
        if requirements.get("washable") is True and product["washable"] != "yes":
            conflicts.append(f"Washability is not verified for {product['name']}")
    context = "\n\n".join(doc.page_content for doc in documents[:3])
    compact_recommendations = [{"name": rec["name"], "estimate": rec["estimate"]}
                               for rec in recommendations]
    calculation = {"net_area_m2": area, "recommendations": compact_recommendations,
                   "missing": missing, "assumptions": assumptions}
    if trace is not None:
        trace['calculations'] = calculation
    # Render facts and explanations from validated state and deterministic tools.
    # A second model call previously generated prose that was discarded.
    reasons = [f"{p['name']}: verified {p['use']} use"
               + (f", {p['finish']} finish" if p['finish'] else "")
               + (", washable" if p['washable'] == 'yes' else "")
               for p in candidates]
    instructions = "; ".join(dict.fromkeys(p["application"] for p in candidates if p["application"])) or None
    result = {"customer_intent": current["intent"], "language": "ar" if is_arabic(question) else "en",
              "recommendation_reasons": reasons,
              "application_instructions": instructions,
              "follow_up_question": follow_up(question, missing, candidates, requirements),
              "requirements": requirements, "missing_information": missing,
              "recommended_products": recommendations, "estimated_paintable_area_m2": area,
              "assumptions": assumptions, "conflicts": conflicts,
              "retrieved_references": [{"title": doc.metadata.get("title"),
                "source": doc.metadata.get("source"), "section": doc.metadata.get("section")}
                for doc in documents]}
    if re.search(r'\bwarranty\b|ضمان', question, re.I):
        result['notice'] = ('مدة الضمان غير موثّقة في بياناتنا. راجع الشركة المصنعة.' if is_arabic(question)
                            else 'Warranty information is not verified in this catalog. Check with the manufacturer.')
        result['follow_up_question'] = None
    if current['intent'] == 'question' and not any(k in updates for k in ('length_m', 'width_m', 'height_m', 'coats', 'budget_egp', 'openings_m2')):
        ar = is_arabic(question)
        result['read_only'] = True
        result['message'] = result.get('notice') or ('مفيش إجابة موثّقة للسؤال ده في الكتالوج.' if ar
                                                      else 'The catalog does not contain a verified answer to that question.')
        selected = updates.get('product_names') or previous.get('product_names') or [
            r['name'] for r in state.get('recommendations', [])]
        p = next((product for product in candidates if product['name'] in selected), None)
        if explanation and p:
            if ar:
                use = {'interior': 'داخلي', 'exterior': 'خارجي'}.get(p['use'], p['use'])
                washable = ' وقابل للغسيل' if p['washable'] == 'yes' else ''
                result['message'] = f"{p['name']} مخصص للاستخدام {use}{washable} حسب بيانات المنتج."
            else:
                washable = ', and is washable' if p['washable'] == 'yes' else ''
                result['message'] = f"{p['name']} is intended for {p['use']} use{washable}, according to the catalog."
        elif explanation:
            result['message'] = ('محتاج اسم المنتج أو ترشيح سابق عشان أوضح السبب.' if ar else
                                 'Please name the product or request a recommendation first.')
        if re.search(r'coverage|تغطية|يغطي', question, re.I) and candidates:
            p = candidates[0]
            if p['coverage_min_m2_per_l'] and p['coverage_max_m2_per_l']:
                result['message'] = f"{p['name']}: {p['coverage_min_m2_per_l']}–{p['coverage_max_m2_per_l']} m²/L."
        result['recommended_products'] = []
        result['application_instructions'] = None
        result['follow_up_question'] = None
        # Questions about catalog facts do not change the room or selection.
        requirements = dict(state['requirements'])
        result['requirements'] = requirements
        remember(state, 'user', question)
        remember(state, 'assistant', json.dumps(result, ensure_ascii=False))
        return result
    elif recommendations and area is not None:
        ar = is_arabic(question)
        estimate = recommendations[0].get('estimate') or {}
        if 'conservative_l' in estimate:
            result['message'] = (f"مساحة الحوائط {area:g} م². الكمية من {estimate['optimistic_l']:.2f} إلى {estimate['conservative_l']:.2f} لتر. "
                                 if ar else f"Wall area is {area:g} m². The estimate is {estimate['optimistic_l']:.2f}–{estimate['conservative_l']:.2f} L. ")
            result['message'] += budget_message(estimate, ar)
    if current["intent"] == "compare" and not any(k in updates for k in ('length_m', 'width_m', 'height_m', 'coats', 'budget_egp', 'openings_m2')):
        if len(candidates) >= 2:
            first, second = candidates[:2]
            result['comparison'] = compare_products(first, second)
            result['message'] = (f"{first['name']} و{second['name']}: المقارنة حسب بيانات الكتالوج." if is_arabic(question)
                                 else f"Comparing {first['name']} and {second['name']} using catalog specifications.")
        else:
            result['message'] = ('محتاج اسمين موثّقين للمقارنة.' if is_arabic(question)
                                 else 'Please name two verified catalog products to compare.')
        result.update(read_only=True, requirements=dict(state['requirements']), recommended_products=[],
                      application_instructions=None, follow_up_question=None)
        remember(state, 'user', question)
        remember(state, 'assistant', json.dumps(result, ensure_ascii=False))
        return result
    state["requirements"] = requirements
    remember(state, "user", question)
    remember(state, "assistant", json.dumps(result, ensure_ascii=False))
    state["recommendations"] = recommendations
    return result
