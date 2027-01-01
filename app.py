"""PaintMind AI Streamlit interface."""
import streamlit as st
from src.catalog import products, demo_prices
from src.config import EMBEDDING_MODEL, OLLAMA_MODEL
from src.memory import new_conversation, reset_conversation
from src.tools import gross_wall_area, net_wall_area, quantity_range, package_plan, budget_status, compare_products

st.set_page_config(page_title="PaintMind AI", page_icon="🎨", layout="wide")

if "conversation" not in st.session_state:
    st.session_state.conversation = new_conversation()

@st.cache_resource(show_spinner="Loading multilingual embeddings and building FAISS index…")
def knowledge_base():
    from src.rag import build_index
    return build_index(save=False)

@st.cache_resource(show_spinner="Loading local generation model…")
def local_model():
    from src.chains import LocalOllamaLLM
    return LocalOllamaLLM()


def show_advice(response):
    ar = response.get("language") == "ar"
    def label(en, arabic):
        return arabic if ar else en
    if response.get('message'):
        st.write(response['message'])
    if response.get('read_only'):
        if response.get('comparison'):
            st.table([{'Specification': key, **values} for key, values in response['comparison'].items()])
        for ref in response.get('retrieved_references', []):
            if ref.get('title') and (ref.get('source') or '').startswith('https://'):
                st.markdown(f"[{ref['title']}]({ref['source']})")
        return
    st.markdown(label("**Painting advice**", "**اقتراحات الدهان**"))
    if response.get('notice'):
        st.info(response['notice'])
    if response.get("estimated_paintable_area_m2") is not None:
        st.write(f"**{label('Estimated paintable walls', 'مساحة الحوائط للدهان')}:** {response['estimated_paintable_area_m2']:.1f} m²")
    if response.get("assumptions"):
        st.caption("نفترض أن مساحة الفتحات صفر حتى تحددها." if ar else "Assumptions: " + "; ".join(response["assumptions"]))
    if response.get("missing_information"):
        st.info(label("Room dimensions are needed for an estimate.", "محتاجين أبعاد الأوضة لحساب الكمية."))
    if not response.get("recommended_products"):
        st.warning(label("No sourced product match was found for the stated requirements.", "ملقيناش منتج موثّق يطابق طلبك."))
    for conflict in response.get("conflicts", []):
        st.warning(conflict)
    for rec in response.get("recommended_products", []):
        with st.container(border=True):
            use = {'interior': 'داخلي', 'exterior': 'خارجي'}.get(rec['use'], rec['use']) if ar else rec['use']
            finish = {'silky': 'حريري', 'silk': 'حريري', 'matt': 'مطفي'}.get(rec['finish'], 'غير موثّق') if ar else rec['finish'] or 'finish unverified'
            st.markdown(f"**{rec['name']}** · {use} · {finish}")
            if ar and rec['use'] in ('interior', 'exterior'):
                st.caption('مناسب للاستخدام الداخلي حسب بيانات المنتج.' if rec['use'] == 'interior'
                           else 'مخصص للاستخدام الخارجي حسب بيانات المنتج.')
            estimate = rec.get("estimate")
            if estimate and "conservative_l" in estimate:
                if ar:
                    st.write(f"الكمية التقريبية من **{estimate['optimistic_l']:.2f}** إلى **{estimate['conservative_l']:.2f}** لتر")
                else:
                    st.write(f"Quantity range: **{estimate['optimistic_l']:.2f}–{estimate['conservative_l']:.2f} L**")
                packages = '، '.join(f'{count} × {float(size):g} L' for size, count in estimate['packages'].items())
                st.write(f"{label('Packages', 'العبوات')}: {packages} · {estimate['purchased_l']:g} L")
                status = {'over budget': 'أعلى من الميزانية', 'within budget': 'ضمن الميزانية', 'unknown': 'الميزانية غير محددة'}.get(estimate['budget_status']) if ar else estimate['budget_status']
                st.write(f"{label('Synthetic estimated cost', 'التكلفة التقديرية التجريبية')}: **{estimate['estimated_cost_egp']:.0f} EGP** · {status}")
                diff = estimate.get('budget_difference_egp')
                if diff is not None:
                    if diff > 0:
                        st.caption(f"{label('Over budget by', 'الزيادة عن الميزانية')}: {diff:g} EGP")
                    else:
                        st.caption(f"{label('Budget remaining', 'المتبقي من الميزانية')}: {abs(diff):g} EGP")
            elif estimate:
                st.caption('البيانات اللازمة لحساب الكمية والتكلفة غير موثّقة.' if ar else estimate['note'])
            st.markdown(f"[{label('Official product source', 'مصدر المنتج الرسمي')}]({rec['source_url']})")
    if response.get('comparison'):
        st.table([{'Specification': key, **values} for key, values in response['comparison'].items()])
    if response.get("application_instructions") and not ar:
        st.write("**Application:** " + response["application_instructions"])
    elif ar and response.get('application_instructions') == 'roller recommended; brush for corners':
        st.write('طريقة التطبيق الموصى بها استخدام الرول للحوائط والفرشاة للأركان.')
    if response.get("follow_up_question"):
        st.write(response["follow_up_question"])
    with st.expander(label("Retrieved references and structured result", "المصادر وتفاصيل النتيجة")):
        for ref in response.get("retrieved_references", []):
            title, source = ref.get('title'), ref.get('source')
            if not title or not source:
                continue
            st.markdown(f"- [{title}]({source})" if source.startswith("https://") else f"- {title}: {source}")
        st.json(response)

st.title("🎨 PaintMind AI")
st.caption("Intelligent paint store assistant & sales advisor · Mohamed Ahmed Khattab")
st.info("Educational demonstration. All displayed prices are **synthetic**, not current market quotes or inventory.")

tab_chat, tab_calc, tab_catalog, tab_about = st.tabs(["AI advisor", "Paint calculator", "Product catalog", "About"])

with tab_chat:
    st.subheader("Ask about your painting project")
    st.write("The AI advisor uses a local Ollama model and multilingual FAISS embeddings. Install Ollama and pull the model before chatting. The calculator and catalog work independently.")
    st.caption(f"Generation: Ollama {OLLAMA_MODEL} · Embeddings: {EMBEDDING_MODEL}")
    if st.button("Reset conversation"):
        reset_conversation(st.session_state.conversation)
        st.rerun()
    for item in st.session_state.conversation["history"]:
        with st.chat_message(item["role"]):
            if item["role"] == "assistant":
                import json
                try:
                    response = json.loads(item["content"])
                    show_advice(response)
                except (ValueError, TypeError):
                    st.write(item["content"])
            else:
                st.write(item["content"])
    question = st.chat_input("Example: My 4 × 5 m bedroom has 3 m walls. Washable paint, 3000 EGP budget.", submit_mode="disable")
    if question:
        try:
            from src.chains import respond
            result = respond(question, st.session_state.conversation, knowledge_base(), local_model())
            st.rerun()
        except Exception as exc:
            st.error(f"AI advisor could not complete the request: {exc}")

with tab_calc:
    st.subheader("Wall paint and cost calculator")
    st.caption("Rectangular room; metres. Enter total measured doors/windows area in m². Default 0 means no openings were supplied.")
    a, b, c = st.columns(3)
    length = a.number_input("Length (m)", min_value=0.01, value=4.0)
    width = b.number_input("Width (m)", min_value=0.01, value=5.0)
    height = c.number_input("Wall height (m)", min_value=0.01, value=3.0)
    a, b, c = st.columns(3)
    openings = a.number_input("Doors/windows area (m²)", min_value=0.0, value=0.0)
    coats = b.number_input("Coats", min_value=1, step=1, value=2)
    budget = c.number_input("Budget (EGP)", min_value=0.0, value=3000.0)
    if st.button("Calculate", type="primary"):
        try:
            gross = gross_wall_area(length, width, height)
            net = net_wall_area(gross, openings)
            quantity = quantity_range(net, coats, 7.6, 12.7)
            prices = {float(p["package_l"]): float(p["price_egp"]) for p in demo_prices() if p["product_id"] == "JOT-WON"}
            plan = package_plan(quantity["conservative_l"], [1, 3, 10], prices)
            x, y, z = st.columns(3)
            x.metric("Gross walls", f"{gross:.1f} m²")
            y.metric("Net walls", f"{net:.1f} m²")
            z.metric("Conservative quantity", f"{quantity['conservative_l']:.2f} L")
            st.write(f"**Optimistic quantity:** {quantity['optimistic_l']:.2f} L")
            st.write(f"**Wonderwall package plan:** {plan['packages']} · {plan['purchased_l']:.1f} L purchased")
            st.write(f"**Synthetic estimated cost:** {plan['estimated_cost_egp']:.0f} EGP · {budget_status(plan['estimated_cost_egp'], budget)}")
            st.caption("Based on the verified theoretical Wonderwall 7.6–12.7 m²/L range and Egypt 1/3/10 L packages. Actual coverage varies; primer and labor are excluded.")
            st.markdown("[Fenomastic Wonderwall technical sheet](https://www.jotun.com/Datasheets/Download?url=%2FTDS%2FTDS__35262__Fenomastic+Wonderwall__Euk__GB.pdf)")
        except ValueError as exc:
            st.error(str(exc))

with tab_catalog:
    st.subheader("Verified product catalog")
    st.caption("Unknown specifications are blank. Source links lead to the manufacturer's pages.")
    catalog = products()
    with st.expander("Compare two products"):
        left, right = st.columns(2)
        first_name = left.selectbox("First product", [p["name"] for p in catalog], index=0)
        second_name = right.selectbox("Second product", [p["name"] for p in catalog], index=1)
        first = next(p for p in catalog if p["name"] == first_name)
        second = next(p for p in catalog if p["name"] == second_name)
        try:
            comparison = compare_products(first, second)
            st.table([{"Specification": key.replace("_", " "), **values}
                      for key, values in comparison.items()])
        except ValueError as exc:
            st.warning(str(exc))
    selection = st.selectbox("Use", ["all", "interior", "exterior"])
    search = st.text_input("Search products")
    for p in catalog:
        if search.strip().casefold() not in p['name'].casefold():
            continue
        if selection != "all" and p["use"] != selection:
            continue
        with st.container(border=True):
            st.markdown(f"### {p['name']}")
            st.write(f"{p['manufacturer']} · {p['use']} · {p['finish'] or 'finish unverified'}")
            st.write(f"Surfaces: {p['surfaces']}")
            if p["product_id"] == "JOT-WON":
                st.write("Coverage: 7.6–12.7 m²/L per coat; 2 coats; Egypt packages: 1, 3, 10 L")
            st.markdown(f"[Official source]({p['source_url']}) · {p['verification']}")

with tab_about:
    st.subheader("How it works")
    st.write("Catalog records → 500-character overlapping chunks → multilingual Hugging Face embeddings → FAISS similarity search → two local prompt chains → validated structured output. Python tools calculate wall area, paint quantity, packages, and cost.")
    st.write("The assistant asks for missing dimensions, preserves context within this browser session, and displays source links. No sales or orders are processed.")
