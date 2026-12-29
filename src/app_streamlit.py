"""Minimal web UI for the demo video.

Run with: streamlit run src/app_streamlit.py
"""
import sys
import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.rag import PROMPT_IMPROVED, answer_question
from src.retrieval import ChunkIndex

st.set_page_config(page_title="Curriculum AI Assistant")


@st.cache_resource
def get_index():
    return ChunkIndex.from_file("data/chunks.json")


st.title("Curriculum AI Assistant")
st.caption(
    "Runs fully on this laptop. Qwen2.5-1.5B-Instruct + BM25 retrieval over the "
    "AICTE AI & Data Science model curriculum (157 pages). No cloud API."
)

index = get_index()
question = st.text_input("Ask a question about the curriculum:")

if question:
    with st.spinner("Thinking (local model, first query loads weights)..."):
        t0 = time.time()
        result = answer_question(index, question, system_prompt=PROMPT_IMPROVED)
        elapsed = time.time() - t0

    st.subheader("Answer")
    st.write(result.answer_text)

    pages = result.cited_pages or result.retrieved_pages
    st.info(f"Source page(s) used: {pages}  ·  answered in {elapsed:.1f}s")

    with st.expander("Show the retrieved passages (what the model actually read)"):
        for chunk in result.retrieved_chunks:
            st.markdown(f"**Page {chunk['page']}** (relevance score {chunk['score']:.2f})")
            st.write(chunk["text"])
