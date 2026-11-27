from typing import TypedDict

from langgraph.graph import END, START, StateGraph


class Compteur(TypedDict):
    valeur: int
    cible: int


graph = (
    StateGraph(Compteur)
    .add_node("incrementer", lambda state: {"valeur": state["valeur"] + 1})
    .add_edge(START, "incrementer")
    .add_conditional_edges("incrementer", lambda state: state["valeur"] < state["cible"],
                           {True: "incrementer", False: END})
    .compile()
)

if __name__ == "__main__":
    for step in graph.stream({"valeur": 0, "cible": 3}):
        print(step)
