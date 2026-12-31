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
        current = validate_extraction(explicit_facts(question, parse_extraction(raw)))
        if trace is not None:
            trace.update(raw_extraction=raw, normalized_extraction=dict(current))
    except Exception as exc:
        raise ValueError(f"Could not parse customer requirements: {exc}") from exc
    previous = state["requirements"]
    if previous and current['intent'] == 'question' and current.get('coats') is not None:
        current['intent'] = 'calculate'
    requirements = merge_facts(previous, current, question)
    latest = normalize(question)
    if (current.get('length_m') and current.get('width_m') and current.get('height_m')
            and re.search(r'\d\s*(?:by|x|×|في)\s*\d', latest)
            and re.search(r'height|high|ارتفاع|عالي', latest) and not current.get('product_names')):
        requirements.pop('product_names', None)
    # Optional fields absent from this turn must not replace earlier facts with guesses.
    requirements["intent"] = current["intent"]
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
    try:
        raw_answer = answer_chain.predict(question=question,
            requirements=json.dumps(requirements, ensure_ascii=False), context=context,
            calculations=json.dumps(calculation, ensure_ascii=False))
        if trace is not None:
            trace['raw_answer'] = raw_answer
        prose = validate_answer(ANSWER_PARSER.parse(raw_answer))
    except Exception:
        # The verified calculation remains usable if optional prose fails validation.
        prose = {}
    # Factual output and follow-ups come from validated facts and Python tools.
    # Model prose is parsed for the trace but never used as product data.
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
    if current["intent"] == "compare" and len(candidates) >= 2:
        result["comparison"] = compare_products(candidates[0], candidates[1])
    state["requirements"] = requirements
    remember(state, "user", question)
    remember(state, "assistant", json.dumps(result, ensure_ascii=False))
    state["recommendations"] = recommendations
    return result
