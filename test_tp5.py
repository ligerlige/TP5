import base64
import unittest

from tp5.basic_graph import graph
from tp5.corpus import DATA
from tp5.mcp_client import remote_tool
from tp5.rag import run_rag
from tp5.sav import sav_graph

QUESTION = "Mon imprimante PX-200 affiche un voyant clignotant. Que signifie le pictogramme sur la photo jointe ?"


class TestRag(unittest.TestCase):
    def test_boucle(self):
        self.assertEqual(graph.invoke({"valeur": 0, "cible": 3})["valeur"], 3)

    def test_agent_decide(self):
        self.assertEqual(run_rag("Bonjour")["statut"], "accueil")
        self.assertEqual(run_rag("Installer le recto verso sur la PX-200")["statut"], "insuffisant")

    def test_photo_illisible(self):
        self.assertEqual(run_rag(QUESTION, image_base64="???")["statut"], "image_illisible")


class TestSAV(unittest.IsolatedAsyncioTestCase):
    async def test_garanties(self):
        for numero, attendu in [("PX200-0042", "actif"), ("PX200-0007", "expire"),
                                ("PX200-9999", "inconnu"), ("", "manquant")]:
            with self.subTest(numero=numero):
                result = await sav_graph.ainvoke({"question": f"Sous garantie ? {numero}"})
                self.assertEqual((result["categorie"], result["outil"], result["statut"]),
                                 ("garantie", "consulter_garantie", attendu))

    async def test_ambigu(self):
        for question in ["Pouvez-vous m'aider ?", "Voyant orange et garantie encore valable ?"]:
            result = await sav_graph.ainvoke({"question": question})
            self.assertIsNone(result["categorie"])
            self.assertIsNone(result["outil"])
            self.assertEqual(result["statut"], "a_preciser")


class TestMCP(unittest.IsolatedAsyncioTestCase):
    async def test_deux_outils(self):
        self.assertCountEqual(await remote_tool(None, {}), ["rechercher_documentation", "rag_multimodal"])
        result = await remote_tool("rechercher_documentation", {"query": "cartouche PX-200"})
        self.assertEqual(result["sources"][0]["page"], 16)

    async def test_sav_photo(self):
        raw = base64.b64encode((DATA / "img_px200_01.png").read_bytes()).decode("ascii")
        for args in [{"image_ref": "img_px200_01"}, {"image_base64": raw}]:
            events = [event async for event in sav_graph.astream({"question": QUESTION, **args})]
            self.assertEqual([next(iter(event)) for event in events],
                             ["orchestrateur", "agent_documentaire", "orchestrateur_final"])
            result = events[1]["agent_documentaire"]
            self.assertEqual(result["outil"], "rag_multimodal")
            self.assertEqual(result["statut"], "documente")
            self.assertEqual((result["sources"][0]["page"], result["sources"][0]["figure"]), (12, "3"))

    async def test_sav_sans_preuve(self):
        result = await sav_graph.ainvoke({"question": "Comment installer le recto verso sur la PX-200 ?"})
        self.assertEqual(result["categorie"], "documentation")
        self.assertEqual(result["statut"], "insuffisant")
        self.assertFalse(result["sources"])
