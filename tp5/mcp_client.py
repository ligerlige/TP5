import argparse
import asyncio
import json

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from .config import MCP_URL, openai_model


async def remote_tool(name, arguments):
    async with streamable_http_client(MCP_URL) as (read, write, _):
        async with ClientSession(read, write) as session:
            await session.initialize()
            if name is None:
                return [item.name for item in (await session.list_tools()).tools]
            result = await session.call_tool(name, arguments)
            if result.isError:
                raise RuntimeError(f"Échec de l'outil MCP {name}.")
            if result.structuredContent is not None:
                return result.structuredContent
            return json.loads(result.content[0].text)


async def ask_agent(question):
    from langchain.agents import create_agent
    from langchain_mcp_adapters.client import MultiServerMCPClient

    client = MultiServerMCPClient({"documentation": {"transport": "streamable_http", "url": MCP_URL}})
    agent = create_agent(openai_model(), tools=await client.get_tools(),
                         system_prompt="Pour toute question technique, appelle un outil MCP puis cite ses sources.")
    result = await agent.ainvoke({"messages": [{"role": "user", "content": question}]})
    return result["messages"][-1].content


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["list", "search", "rag", "agent"])
    parser.add_argument("question", nargs="?", default="Que signifie le voyant orange de la PX-200 ?")
    parser.add_argument("--image-ref")
    args = parser.parse_args()
    match args.mode:
        case "list":
            result = await remote_tool(None, {})
        case "search":
            result = await remote_tool("rechercher_documentation", {"query": args.question})
        case "rag":
            result = await remote_tool("rag_multimodal", {"question": args.question, "image_ref": args.image_ref})
        case "agent":
            result = await ask_agent(args.question)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
