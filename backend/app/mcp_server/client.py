import asyncio

from app.mcp_server.server import mcp


async def main() -> None:
    tools = await mcp.list_tools()
    print(f"Registered MCP tools ({len(tools)}):")
    for t in tools:
        print(f" - {t.name}: {t.description}")


if __name__ == "__main__":
    asyncio.run(main())
