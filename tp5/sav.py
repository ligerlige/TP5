import re
from typing import Literal, TypedDict

from langchain_core.tools import tool
from langgraph.graph import END, START, StateGraph

from .corpus import normalize
from .mcp_client import remote_tool
from .warranty import consulter_garantie, serial_from

garantie_tool = tool(consulter_garantie, args_schema={
    "type": "object", "properties": {"numero": {"type": "string"}}
})


class EtatSAV(TypedDict, total=False):
    question: str
    image_ref: str
    image_base64: str
    categorie: Literal["documentation", "garantie"] | None
    statut: str
    reponse: str
    sources: list[dict]
    outil: str | None


def classer(state: EtatSAV):
    question = normalize(state["question"])
    warranty = bool(re.search(r"\b(garantie|garanti[es]?|couvert[es]?|couverture)\b", question))
    docs = bool(re.search(
        r"\b(voyant|pictogramme|photo|depann\w*|diagnostic|documentation|manuel|erreur|panne|cartouche|encre|"
        r"clignot\w*|papier|wi[- ]?fi|reseau|installer|configurer|imprim\w* plus|bourrage|"
        r"fonctionne plus|reparer|bloqu\w*)\b", question
    )) or bool(state.get("image_ref") or state.get("image_base64"))
    category = None
    if warranty != docs:
        category = "garantie" if warranty else "documentation"
    return {"categorie": category, "sources": [], "outil": None}


async def agent_documentaire(state: EtatSAV):
    arguments = {key: state[key] for key in ("question", "image_ref", "image_base64") if state.get(key)}
    try:
        result = await remote_tool("rag_multimodal", arguments)
    except (OSError, RuntimeError, ExceptionGroup):
        result = {"statut": "mcp_indisponible", "reponse": "Le serveur documentaire MCP est indisponible.", "sources": []}
    return {**result, "outil": "rag_multimodal"}


def agent_garantie(state: EtatSAV):
    serial = serial_from(state["question"])
    result = garantie_tool.invoke({"numero": serial} if serial else {})
    return {"statut": result["statut"], "reponse": result["reponse"], "outil": "consulter_garantie"}


def clarifier(state: EtatSAV):
    return {"statut": "a_preciser",
            "reponse": "Souhaitez-vous un diagnostic dans le manuel ou une vérification de garantie ? "
                       "Reformulez votre demande en précisant le problème ou le numéro de série."}


def orchestrateur_final(state: EtatSAV):
    return {"reponse": state["reponse"]}


sav_graph = (
    StateGraph(EtatSAV)
    .add_node("orchestrateur", classer)
    .add_node("agent_documentaire", agent_documentaire)
    .add_node("agent_garantie", agent_garantie)
    .add_node("clarifier", clarifier)
    .add_node("orchestrateur_final", orchestrateur_final)
    .add_edge(START, "orchestrateur")
    .add_conditional_edges("orchestrateur", lambda state: state["categorie"] or "ambigu", {
        "documentation": "agent_documentaire", "garantie": "agent_garantie", "ambigu": "clarifier",
    })
    .add_edge("agent_documentaire", "orchestrateur_final")
    .add_edge("agent_garantie", "orchestrateur_final")
    .add_edge("clarifier", "orchestrateur_final")
    .add_edge("orchestrateur_final", END)
    .compile()
)
