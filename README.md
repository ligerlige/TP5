# TP 5 · LangChain, LangGraph et MCP

Les exemples des deux notebooks servent de point de départ. Le serveur reprend le principe « RAG as a tool » de l’archive du TP avec deux outils documentaires et le SDK Python FastMCP. Le support de cours présente le scénario PX-200 à la page 16. La photo HEIC fournie montre le schéma du SAV au tableau. Le manuel indexé, le registre et les deux illustrations PNG sont des jeux de démonstration fictifs. La vidéo de synthèse était inaccessible lors de la consultation.

## Installation sous PowerShell

Depuis la racine du projet, avec Python 3.12 ou 3.13 et [uv](https://docs.astral.sh/uv/) disponible sur le PATH, exécuter ce qui suit. Si vous êtes dans le dossier de cours, ouvrez d’abord le sous-dossier `tp5_solution`.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
uv sync --locked --python 3.12 --all-extras
$py = ".\.venv\Scripts\python.exe"
```

Le fichier `uv.lock` fixe les versions résolues. En cas de nouveau terminal dans ce dossier, redéfinir `$py`. Renseigner `OPENAI_API_KEY` dans `.env` pour les agents LangChain, l’agent client MCP et la comparaison visuelle des photos générales. Les modèles par défaut sont `gpt-4.1-mini` et `gpt-4.1`, configurables avec `OPENAI_FAST_MODEL` et `OPENAI_STRONG_MODEL`. Une image non reconnue localement peut être envoyée à OpenAI si la clé est configurée. `TAVILY_API_KEY` sert à la démo Tavily. `LANGSMITH_API_KEY` sert à la connexion LangSmith si Studio la demande. Le SAV avec la maquette et le registre fonctionne sans ces clés.

## Arborescence

```text
tp5_solution/
├── tp5/
│   ├── langchain_demo.py          Agents et outils LangChain
│   ├── basic_graph.py             Boucle LangGraph
│   ├── corpus.py, rag.py          Recherche et graphe documentaire
│   ├── mcp_server.py, mcp_client.py
│   ├── sav.py, warranty.py        Graphe SAV et registre
│   └── data/                      Manuel, figures et registre fictifs
├── streamlit_app.py
├── langgraph.json
├── n8n_workflow.json
├── test_tp5.py
├── pyproject.toml, uv.lock
└── .env.example
```

## D · Démonstration SAV

Dans le premier terminal, démarrer le serveur. Dans le second, lancer Streamlit.

```powershell
# Terminal 1
& $py -m tp5.mcp_server
# Terminal 2
& $py -m streamlit run streamlit_app.py
```

Ouvrir [Streamlit](http://localhost:8501) et choisir **SAV via MCP**. Le routeur applique des règles d’intention. Il demande une précision pour une intention indéterminée ou mixte. Au tour suivant, reformuler la demande avec le contexte nécessaire. Les deux branches rejoignent le nœud de réponse finale.

```mermaid
flowchart TD
    S([Début]) --> O[Orchestrateur]
    O -->|documentation| D[agent_documentaire]
    O -->|garantie| G[agent_garantie]
    O -->|ambigu| C[Demander une précision]
    D -.->|MCP Streamable HTTP| R[rag_multimodal]
    G -.->|lecture locale| W[consulter_garantie]
    D --> F[Orchestrateur final]
    G --> F
    C --> F
    F --> E([Fin])
```

| Saisie | Attendu avec les données fictives |
| --- | --- |
| « Mon imprimante PX-200 affiche un voyant clignotant. Que signifie le pictogramme sur la photo jointe ? » et case `img_px200_01` cochée, ou téléverser le PNG fourni | `documentation`, MCP, bourrage papier, p. 12, fig. 3 |
| « Est-ce que mon imprimante est encore sous garantie ? Son numéro de série est PX200-0042. » | `garantie`, garantie active jusqu’au 31/12/2030 inclus |
| « Garantie PX200-0007 ? » | Expirée depuis le 31/12/2024 |
| « Garantie PX200-9999 ? » | Numéro inconnu |
| « Est-elle encore sous garantie ? » | Demande du numéro |
| « Pouvez-vous m’aider ? » | Clarification de la catégorie |
| « Comment installer le recto verso sur la PX-200 ? » sans photo ni référence | `documentation`, preuves insuffisantes |

Le serveur associe chaque passage à une page et éventuellement à une figure. Le texte est recherché par mots-clés. Une photo PNG, JPEG ou WEBP est limitée à 2 Mo. Le serveur compare ses pixels aux maquettes puis, avec une clé OpenAI, demande au modèle de comparer le pictogramme aux figures. Il indique les cas illisibles ou sans correspondance. Les citations sont construites à partir des métadonnées du corpus.

## A · LangChain

Ouvrir `tp5/langchain_demo.py`. Exécuter les variantes suivantes.

| Commande PowerShell | Résultat attendu |
| --- | --- |
| `& $py -m tp5.langchain_demo simple` | Une réponse du modèle |
| `& $py -m tp5.langchain_demo memoire` | Le second tour retrouve Camille et calcule 60 pages en appelant l’outil |
| `& $py -m tp5.langchain_demo middleware` | Modèle fort sur « détaillé », prompt dynamique, pause avant le calcul. Taper `o` pour autoriser |
| `& $py -m tp5.langchain_demo middleware "Fais un appel à convertir_pages avec -3 heures et 20 pages par heure"` | Après approbation, le middleware restitue l’erreur de paramètres au modèle |
| `& $py -m tp5.langchain_demo rag` | Le modèle peut appeler `consulter_manuel` et citer la page 12 et la figure 3 |
| `& $py -m tp5.langchain_demo duckduckgo` | Résultats web si DuckDuckGo est accessible |
| `& $py -m tp5.langchain_demo tavily` | Résultats web si une clé Tavily valide est configurée |
| `& $py -m tp5.langchain_demo repl` | Le script de confiance affiche 55. Le REPL reste dans cette démonstration locale |

Le garde-fou filtre les entrées longues et les chaînes qui ressemblent à des clés. La mémoire en RAM est indexée par `thread_id`. L’approbation suspend le graphe avant l’exécution, puis le même fil reprend avec la décision.

## B · LangGraph et Studio

Ouvrir `tp5/basic_graph.py` et lancer `& $py -m tp5.basic_graph`. La branche conditionnelle relance le nœud d’incrément jusqu’à 3. Dans `tp5/rag.py`, le nœud de décision répond directement à « Bonjour » et déclenche le corpus pour une question technique. Tester les deux entrées dans le parcours **RAG LangGraph local** de Streamlit.

```powershell
$env:LOG_COLOR = "false"
$env:PYTHONUTF8 = "1"
& .\.venv\Scripts\langgraph.exe dev --no-browser --allow-blocking
```

Ouvrir l’URL Studio affichée par la CLI, sélectionner `rag` ou `sav` et soumettre un état avec le champ `question`. Pour `rag`, utiliser `{"question":"Que signifie le voyant orange de la PX-200 ?"}`. Pour `sav`, ajouter `"image_ref":"img_px200_01"` au scénario photo et laisser tourner MCP. Sous Studio, l’option `--allow-blocking` autorise le petit accès aux fichiers locaux dans le graphe. L’onglet API est accessible sur [localhost:2024](http://127.0.0.1:2024/docs).

## C · MCP et n8n

Ouvrir `tp5/mcp_server.py` et `tp5/mcp_client.py`. Le transport Streamable HTTP écoute par défaut sur `http://127.0.0.1:24000/mcp`.

| Outil | Entrées | Résultat |
| --- | --- | --- |
| `rechercher_documentation` | `query` | `sources`, avec manuel, page, figure, image et passage |
| `rag_multimodal` | `question`, `image_ref` facultative, `image_base64` facultative | `statut`, `reponse`, `sources`. Les pixels priment si les deux paramètres image sont fournis |

```powershell
& $py -m tp5.mcp_client list
& $py -m tp5.mcp_client search "Cartouche PX-200"
& $py -m tp5.mcp_client rag "Pictogramme PX-200" --image-ref img_px200_01
& $py -m tp5.mcp_client agent "Que signifie le voyant orange de la PX-200 ?"

$url = "http://127.0.0.1:24000/mcp"
npx --yes @modelcontextprotocol/inspector --cli $url --transport http --method tools/list
npx --yes @modelcontextprotocol/inspector --cli $url --transport http --method tools/call --tool-name rechercher_documentation --tool-arg "query=Cartouche PX-200"
npx --yes @modelcontextprotocol/inspector --cli $url --transport http --method tools/call --tool-name rag_multimodal --tool-arg "question=Pictogramme PX-200" --tool-arg "image_ref=img_px200_01"
```

Pour n8n, importer le workflow puis démarrer l’instance locale avec ces commandes PowerShell.

```powershell
npx --yes n8n import:workflow --input=n8n_workflow.json
npx --yes n8n start
```

L’éditeur est accessible sur [localhost:5678](http://localhost:5678). Pour une instance déjà démarrée, **Import from File** permet d’importer le fichier depuis l’éditeur. Dans **OpenAI Chat Model**, sélectionner vos identifiants OpenAI. Dans **MCP documentation**, renseigner `http://127.0.0.1:24000/mcp` et choisir **HTTP Streamable**. Cette URL suppose que n8n s’exécute directement sur le même hôte. En conteneur, utiliser l’adresse joignable de l’hôte et adapter l’écoute MCP au réseau local.

Ouvrir le chat de test dans l’éditeur n8n et envoyer « Utilise rag_multimodal pour le pictogramme PX-200, référence img_px200_01 ». Dans l’exécution, vérifier l’appel MCP et la citation p. 12, fig. 3. [Paramètres du nœud MCP dans le dépôt n8n](https://github.com/n8n-io/n8n/blob/master/packages/%40n8n/nodes-langchain/nodes/mcp/McpClientTool/McpClientTool.node.ts)

## Vérifications reproductibles

Démarrer MCP dans le premier terminal, puis lancer les tests dans le second.

```powershell
& $py -m unittest -v
```

Les tests couvrent la boucle, les deux outils MCP, la référence fictive et l’envoi réel du PNG, le chemin exact des nœuds SAV, une photo illisible, les quatre statuts de garantie, les demandes ambiguës et l’absence de passage probant.

Sur l’environnement Windows du TP, les huit tests ont réussi. MCP Inspector a listé et appelé les deux outils. Streamlit a été démarré et son banc de test a soumis le cas photo, le cas garantie et un salut en mode RAG. Les trois graphes ont été chargés et exécutés par l’API locale de Studio. Le REPL a affiché 55 et les mécanismes d’approbation, de refus et de garde-fou ont été vérifiés avec un modèle simulé. L’appel DuckDuckGo a dépassé son délai. Les appels OpenAI et Tavily nécessitent les clés correspondantes.

Le CLI n8n 2.49.8 a importé le workflow dans une instance locale isolée. L’exécution de l’agent dans n8n nécessite des identifiants OpenAI. La vérification de Studio a porté sur l’API locale, l’accès à l’interface graphique étant indisponible pendant le test.
