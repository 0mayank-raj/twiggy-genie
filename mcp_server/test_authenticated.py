import asyncio
import json
import httpx2

from mcp import Client
from mcp.client.streamable_http import streamable_http_client


BASE_URL = "http://127.0.0.1:8001/mcp"
DELIVERY_ADDRESS = "SRM University, Kattankulathur, Chennai"


def parse_result(result):
    """Convert MCP text response into Python JSON data."""
    if result.is_error:
        raise RuntimeError(f"MCP tool failed: {result}")

    for item in result.content:
        if hasattr(item, "text"):
            data = json.loads(item.text)

            if isinstance(data, dict) and data.get("error"):
                raise RuntimeError(f"Backend error: {data}")

            return data

    raise RuntimeError("No response received from MCP tool")


async def main():

    token = input("Paste your JWT token: ").strip()

    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {token}"},
        timeout=httpx2.Timeout(30.0, read=300.0),
    ) as http_client:

        transport = streamable_http_client(
            BASE_URL,
            http_client=http_client
        )

        async with Client(transport) as client:

            # 1. VIEW CART
            print("\n1. Testing view_cart")

            cart = parse_result(
                await client.call_tool("view_cart", {})
            )

            print(json.dumps(cart, indent=2))

            # 2. PREVIEW ORDER
            print("\n2. Testing preview_order")

            preview = parse_result(
                await client.call_tool(
                    "preview_order",
                    {"delivery_address": DELIVERY_ADDRESS}
                )
            )

            print(json.dumps(preview, indent=2))

            confirmation_id = preview["confirmation_id"]

            # 3. PLACE ORDER
            print("\n3. Testing place_order")

            order = parse_result(
                await client.call_tool(
                    "place_order",
                    {
                        "confirmation_id": confirmation_id,
                        "delivery_address": DELIVERY_ADDRESS
                    }
                )
            )

            print(json.dumps(order, indent=2))

            order_id = order["id"]

            # 4. TRACK ORDER
            print("\n4. Testing track_order")

            tracking = parse_result(
                await client.call_tool(
                    "track_order",
                    {"order_id": order_id}
                )
            )

            print(json.dumps(tracking, indent=2))

            # 5. CANCEL ORDER
            print("\n5. Testing cancel_order")

            cancellation = parse_result(
                await client.call_tool(
                    "cancel_order",
                    {"order_id": order_id}
                )
            )

            print(json.dumps(cancellation, indent=2))

            # 6. VERIFY CANCELLATION
            print("\n6. Verifying cancellation with track_order")

            final_tracking = parse_result(
                await client.call_tool(
                    "track_order",
                    {"order_id": order_id}
                )
            )

            print(json.dumps(final_tracking, indent=2))

            print("\n================================")
            print("MCP TESTING COMPLETED")
            print("================================")

            print("Order ID:", order_id)
            print("Final Status:", final_tracking["status"])


if __name__ == "__main__":
    asyncio.run(main())