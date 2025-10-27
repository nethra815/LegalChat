# Run this file with:
#   streamlit run legal_assistant_app.py

import streamlit as st
import json
import re
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# ============================================================
# PAGE CONFIGURATION
# ============================================================
st.set_page_config(
    page_title="LexiBot - Indian Legal Assistant",
    page_icon="⚖️",
    layout="wide"
)

st.title("⚖️ LexiBot: Indian Law NLP Assistant")
st.caption("Ask questions or refer to any IPC/CrPC section in plain English.")
st.markdown("---")

# ============================================================
# LOAD MODEL (CACHED)
# ============================================================
@st.cache_resource
def load_model():
    """Load transformer model for encoding text embeddings."""
    with st.spinner("🔍 Loading semantic model..."):
        return SentenceTransformer("all-MiniLM-L6-v2")

model = load_model()

# ============================================================
# LOAD LEGAL DATA INTO DATABASE
# ============================================================
@st.cache_data
def prepare_database(_model):
    """Build in-memory database of law sections with semantic vectors."""
    with open("cleaned_laws.json", "r", encoding="utf-8") as f:
        sections = json.load(f)

    database = {}
    keys = []
    texts = []

    for k, v in sections.items():
        # Basic validation
        full_text = v.get("full_text", "").strip()
        if len(full_text) < 30:
            continue

        database[k] = v
        keys.append(k)
        texts.append(full_text)

    # Encode all section texts
    with st.spinner("🔢 Encoding section embeddings..."):
        vectors = np.array(_model.encode(texts, show_progress_bar=True))

    return database, keys, vectors


# Initialize legal data once
database, keys, vectors = prepare_database(model)


# ============================================================
# SEARCH FUNCTION
# ============================================================
def search_laws(query, data, keys, vecs, model):
    """Search the database using multiple retrieval strategies."""
    if not query or not data:
        return []

    query_text = query.lower().strip()
    results = []

    # 1️⃣ Direct section number match
    pattern = r"(section\s*)?(\d+[A-Z\-]*)"
    sec_match = re.search(pattern, query_text)
    if sec_match:
        sec_id = sec_match.group(2)
        for k, v in data.items():
            if v["section_number"].lower() == sec_id.lower():
                results.append({
                    "key": k,
                    "info": v,
                    "method": "Exact Section Match",
                    "relevance": 1.0
                })

    # 2️⃣ Semantic search (Sentence Transformer)
    if not vecs.size == 0:
        q_vec = model.encode([query])
        sims = cosine_similarity(q_vec, vecs)[0]
        idx = np.argsort(sims)[::-1][:15]
        for i in idx:
            k = keys[i]
            s = sims[i]
            if s > 0.18:  # threshold
                results.append({
                    "key": k,
                    "info": data[k],
                    "method": "Semantic Match",
                    "relevance": float(s)
                })

    # 3️⃣ Fallback keyword matching
    if len(results) < 5:
        important_words = [w for w in re.findall(r"\b[a-z]{3,}\b", query_text)
                           if w not in {"what", "is", "section", "the", "for", "in", "of", "act"}]
        for k, v in data.items():
            score = sum(word in v["full_text"].lower() for word in important_words)
            if score > 0:
                results.append({
                    "key": k,
                    "info": v,
                    "method": "Keyword Match",
                    "relevance": score / len(important_words)
                })

    # Sort by relevance
    results.sort(key=lambda x: x["relevance"], reverse=True)
    return results[:10]

# ============================================================
# SESSION STATE
# ============================================================
if "history" not in st.session_state:
    st.session_state.history = []

# ============================================================
# MAIN SEARCH INTERFACE
# ============================================================
col1, col2 = st.columns([3, 1])

with col1:
    st.subheader("🧠 Ask Your Legal Query")

    example_queries = [
        "What is Section 420 IPC?",
        "Punishment for theft under Indian Penal Code",
        "Explain rights of arrested person",
        "Tell me about Section 154 CrPC"
    ]

    with st.expander("💬 Example Queries"):
        for q in example_queries:
            st.markdown(f"- {q}")

    user_query = st.text_input(
        "Enter your question:",
        placeholder="e.g. What is the punishment for cheating?",
    )

    if st.button("Search ⚖️") and user_query.strip():
        st.session_state.history.insert(0, user_query)
        with st.spinner("Analyzing and retrieving results..."):
            matches = search_laws(user_query, database, keys, vectors, model)

        if matches:
            st.success(f"✅ Found {len(matches)} relevant sections")
            for idx, r in enumerate(matches, 1):
                sec = r["info"]
                st.markdown(f"### {idx}. Section {sec.get('section_number', '')}: {sec.get('heading', '')}")
                st.caption(f"🔎 Match Type: {r['method']} | Confidence: {r['relevance']*100:.1f}%")
                preview = sec.get("full_text", "")[:500]
                st.write(preview + ("..." if len(sec.get("full_text", "")) > 500 else ""))
                with st.expander("📜 Read Full Text"):
                    st.write(sec.get("full_text", ""))
                st.divider()
        else:
            st.warning("No relevant sections found. Try rephrasing your query.")

with col2:
    st.subheader("🕒 Recent Searches")
    if st.button("Clear History"):
        st.session_state.history = []
    for i, q in enumerate(st.session_state.history[:10], 1):
        if st.button(f"{i}. {q}", key=f"hist_{i}"):
            st.experimental_set_query_params(q=q)
            st.rerun()

st.markdown("---")
st.caption("© 2025 LegalBot | Built with ❤️ for Indian Legal Awareness")
