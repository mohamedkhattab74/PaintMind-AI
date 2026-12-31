"""Rebuildable FAISS knowledge base from project-owned factual records."""
import re
from langchain_core.documents import Document
from langchain_text_splitters import CharacterTextSplitter
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from .catalog import products
from .config import DATA, EMBEDDING_MODEL, CHUNK_SIZE, CHUNK_OVERLAP, INDEX

SEARCH_ALIASES = {
    "JOT-WON": "فينوماستك وندروول دهان داخلي حريري قابل للغسيل",
    "JOT-MPC": "ماجستيك بيور كولور دهان داخلي مطفي قابل للغسيل",
    "JOT-JMAT": "جوتاشيلد مات دهان خارجي مطفي",
    "JOT-ETER": "جوتاشيلد اترنا دهان خارجي حريري",
    "JOT-CLM": "جوتاشيلد كولور لاست مات دهان خارجي مطفي",
    "JOT-CX": "جوتاشيلد كولور اكستريم دهان خارجي",
}


def load_documents():
    docs = []
    for product in products():
        lines = [f"name: {product['name']}", f"Arabic search aliases (project-authored): {SEARCH_ALIASES[product['product_id']]}"]
        lines += [f"{key}: {value}" for key, value in product.items() if key != "name" and value and value.strip()]
        docs.append(Document(page_content="\n".join(lines), metadata={
            "source": product["source_url"], "product_id": product["product_id"],
            "title": product["source_title"], "section": product["source_section"]}))
    for filename in ("painting_guide.md", "faq.md", "store_policies.md"):
        docs.append(Document(page_content=(DATA / filename).read_text(encoding="utf-8"),
                             metadata={"source": f"data/{filename}", "title": filename}))
    return docs


def chunks():
    splitter = CharacterTextSplitter(separator="\n", chunk_size=CHUNK_SIZE,
                                     chunk_overlap=CHUNK_OVERLAP)
    return splitter.split_documents(load_documents())


def build_index(save=True):
    embedding = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    store = FAISS.from_documents(chunks(), embedding)
    if save:
        INDEX.mkdir(parents=True, exist_ok=True)
        store.save_local(str(INDEX))
    return store


def retrieve(store, question, k=4):
    if not question.strip():
        raise ValueError("Question is empty")
    hits = store.similarity_search(question, k=max(k * 6, 30))
    complete = {d.metadata.get("product_id") or d.metadata.get("source"): d for d in load_documents()}
    query_tokens = set(re.findall(r"\w+", question.lower()))
    ranked = []
    seen = set()
    for position, chunk in enumerate(hits):
        key = chunk.metadata.get("product_id") or chunk.metadata.get("source")
        if key in seen:
            continue
        seen.add(key)
        doc = complete[key]
        haystack = doc.page_content.lower()
        overlap = len(query_tokens & set(re.findall(r"\w+", haystack)))
        name = next((p["name"].lower() for p in products() if p["product_id"] == key), "")
        exact_name = bool(name and name in question.lower())
        ranked.append((int(exact_name) * 10 + overlap + 1 / (position + 1), doc))
    return [doc for _, doc in sorted(ranked, key=lambda item: item[0], reverse=True)[:k]]


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    if args.build:
        index = build_index()
        print(f"Built {len(chunks())} chunks at {INDEX}")
