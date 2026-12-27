import asyncio

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def main():

    async with streamable_http_client(
        "http://127.0.0.1:8001/mcp"
    ) as (read_stream, write_stream, get_session_id):

        async with ClientSession(
            read_stream,
            write_stream
        ) as session:

            await session.initialize()

            result = await session.list_tools()

            print("\nAvailable MCP Tools:\n")

            for tool in result.tools:
                print("-", tool.name)

            print(f"\nTotal tools: {len(result.tools)}")


if __name__ == "__main__":
    asyncio.run(main())