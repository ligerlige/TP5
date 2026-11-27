import asyncio
import base64

import streamlit as st

from tp5.corpus import DATA, MAX_IMAGE_BYTES
from tp5.rag import run_rag
from tp5.sav import sav_graph

st.set_page_config(page_title="TP5 · Assistant SAV", page_icon="🖨️")
st.title("Assistant SAV")
mode = st.sidebar.radio("Parcours", ["SAV via MCP", "RAG LangGraph local"])
demo = st.sidebar.checkbox("Utiliser le pictogramme fictif img_px200_01")
if demo:
    st.sidebar.image(str(DATA / "img_px200_01.png"))
upload = st.sidebar.file_uploader("Photo facultative, 2 Mo maximum", type=["png", "jpg", "jpeg", "webp"])

if "history" not in st.session_state:
    st.session_state.history = {}
history = st.session_state.history.setdefault(mode, [])


def show_answer(result):
    if mode == "SAV via MCP":
        st.caption(f"Catégorie · {result['categorie'] or 'À préciser'}")
    st.text(result["reponse"])
    for source in result["sources"]:
        figure = f" · figure {source['figure']}" if source["figure"] else ""
        st.caption(f"{source['manuel']} · page {source['page']}{figure}")
        if source["image"]:
            st.image(str(DATA / source["image"]), width=280)


for question, result in history:
    with st.chat_message("user"):
        st.text(question)
    with st.chat_message("assistant"):
        show_answer(result)

if question := st.chat_input("Décrivez votre problème ou indiquez votre numéro de série"):
    if upload and upload.size > MAX_IMAGE_BYTES:
        st.error("La photo dépasse 2 Mo.")
        st.stop()
    fields = {"question": question}
    if upload:
        fields["image_base64"] = base64.b64encode(upload.getvalue()).decode("ascii")
    elif demo and (mode == "RAG LangGraph local" or not any(
        word in question.casefold() for word in ("garantie", "garanti", "couvert")
    )):
        fields["image_ref"] = "img_px200_01"
    with st.chat_message("user"):
        st.text(question)
    with st.chat_message("assistant"):
        with st.spinner("Recherche en cours…"):
            result = asyncio.run(sav_graph.ainvoke(fields)) if mode == "SAV via MCP" else run_rag(**fields)
        show_answer(result)
    history.append((question, result))
