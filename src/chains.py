"""Two taught prompt chains around deterministic retrieval and calculations."""
import json
from langchain_core.language_models.llms import LLM
from langchain_core.prompts import PromptTemplate
from langchain_classic.chains import LLMChain
from pydantic import PrivateAttr
from .catalog import demo_prices, products
from .memory import remember
from .prompts import EXTRACT_TEMPLATE, ANSWER_TEMPLATE
from .schemas import (EXTRACTION_PARSER, ANSWER_PARSER,
                      validate_extraction, validate_answer)
from .tools import (gross_wall_area, net_wall_area, quantity_range,
                    package_plan, budget_status)
from .rag import retrieve
from .config import GENERATION_MODEL, OLLAMA_MODEL, OLLAMA_ENDPOINT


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
    for product in products():
        if product["product_id"] not in ids:
            continue
        if requirements.get("use") and product["use"] != requirements["use"]:
            continue
        if requirements.get("washable") is True and product["washable"] != "yes":
            continue
        if requirements.get("finish") and requirements["finish"].lower() not in product["finish"].lower():
            continue
        names = requirements.get("product_names") or []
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
    plan["budget_status"] = budget_status(plan["estimated_cost_egp"], requirements.get("budget_egp"))
    return {**quantity, **plan}


def respond(question, state, store, llm):
    """Return a validated, source-bound response; raise clear errors to the UI."""
    extraction_chain, answer_chain = make_chains(llm)
    history = [item for item in state["history"][-6:] if item["role"] == "user"]
    try:
        raw = extraction_chain.predict(history=json.dumps(history, ensure_ascii=False), question=question)
        current = validate_extraction(EXTRACTION_PARSER.parse(raw))
    except Exception as exc:
        raise ValueError(f"Could not parse customer requirements: {exc}") from exc
    previous = state["requirements"]
    requirements = {**previous, **{key: value for key, value in current.items() if value is not None and value != []}}
    state["requirements"] = requirements
    missing = [key for key in ("length_m", "width_m", "height_m") if requirements.get(key) is None]
    assumptions = []
    area = None
    if not missing:
        gross = gross_wall_area(requirements["length_m"], requirements["width_m"], requirements["height_m"])
        openings = requirements.get("openings_m2")
        if openings is None:
            openings = 0
            assumptions.append("Opening area assumed 0 m²; supply door/window dimensions for a better estimate")
        area = net_wall_area(gross, openings)
    documents = retrieve(store, question + " " + json.dumps(requirements, ensure_ascii=False), k=6)
    candidates = _candidate_products(documents, requirements)
    recommendations = []
    for product in candidates:
        recommendations.append({"product_id": product["product_id"], "name": product["name"],
                                "use": product["use"], "finish": product["finish"],
                                "source_url": product["source_url"],
                                "estimate": _estimate(product, requirements, area)})
    context = "\n\n".join(doc.page_content for doc in documents[:3])
    compact_recommendations = [{"name": rec["name"], "estimate": rec["estimate"]}
                               for rec in recommendations]
    calculation = {"net_area_m2": area, "recommendations": compact_recommendations,
                   "missing": missing, "assumptions": assumptions}
    try:
        raw_answer = answer_chain.predict(question=question,
            requirements=json.dumps(requirements, ensure_ascii=False), context=context,
            calculations=json.dumps(calculation, ensure_ascii=False))
        prose = validate_answer(ANSWER_PARSER.parse(raw_answer))
    except Exception as exc:
        raise ValueError(f"Could not parse grounded answer: {exc}") from exc
    # Factual output comes only from source rows and Python tools. The language
    # model supplies intent wording and a follow-up, never product specifications.
    reasons = [f"{p['name']}: verified {p['use']} use"
               + (f", {p['finish']} finish" if p['finish'] else "")
               + (", washable" if p['washable'] == 'yes' else "")
               for p in candidates]
    instructions = "; ".join(dict.fromkeys(p["application"] for p in candidates if p["application"])) or None
    result = {"customer_intent": prose["customer_intent"],
              "recommendation_reasons": reasons,
              "application_instructions": instructions,
              "follow_up_question": prose.get("follow_up_question"),
              "requirements": requirements, "missing_information": missing,
              "recommended_products": recommendations, "estimated_paintable_area_m2": area,
              "assumptions": assumptions,
              "retrieved_references": [{"title": doc.metadata.get("title"),
                "source": doc.metadata.get("source"), "section": doc.metadata.get("section")}
                for doc in documents]}
    remember(state, "user", question)
    remember(state, "assistant", json.dumps(result, ensure_ascii=False))
    state["recommendations"] = recommendations
    return result
