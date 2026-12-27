import asyncio

from langchain_mcp_adapters.client import MultiServerMCPClient


async def main():

    token = input("Paste your JWT token: ").strip()

    client = MultiServerMCPClient(
        {
            "twiggy": {
                "transport": "streamable_http",
                "url": "http://127.0.0.1:8001/mcp",
                "headers": {
                    "Authorization": f"Bearer {token}"
                }
            }
        }
    )

    tools = await client.get_tools()

    print("\nConnected to Twiggy Genie MCP Server!")
    print("\nAvailable tools:\n")

    for tool in tools:
        print("-", tool.name)

    print("\nTotal tools:", len(tools))


if __name__ == "__main__":
    asyncio.run(main())