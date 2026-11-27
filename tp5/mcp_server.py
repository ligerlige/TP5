import os

from mcp.server.fastmcp import FastMCP

from .corpus import search
from .rag import run_rag

mcp = FastMCP("tp5-documentation", host=os.getenv("MCP_HOST", "127.0.0.1"),
              port=int(os.getenv("MCP_PORT", "24000")), stateless_http=True,
              json_response=True)


@mcp.tool()
def rechercher_documentation(query: str) -> dict:
    """Retrouve les passages et références du manuel fictif à partir d'une question."""
    return {"sources": [passage.source() for passage in search(query)]}


@mcp.tool()
def rag_multimodal(question: str, image_ref: str | None = None,
                   image_base64: str | None = None) -> dict:
    """Répond sur le manuel avec citations. Photo PNG/JPEG/WEBP en base64 (2 Mo) ou référence fictive."""
    return run_rag(question, image_ref, image_base64)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
