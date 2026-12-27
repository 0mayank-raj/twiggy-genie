import asyncio
import httpx
import json
import re
import os

from dotenv import load_dotenv
from agent.graph import build_agent

load_dotenv("backend/.env")

BACKEND_URL = os.getenv(
    "BACKEND_URL",
    "http://127.0.0.1:8000"
)


def extract_preview(messages):
    for message in reversed(messages):
        if message.type == "tool" and message.name == "preview_order":
            content = message.content

            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and "text" in item:
                        try:
                            data = json.loads(item["text"])
                            if "confirmation_id" in data:
                                return data
                        except (ValueError, TypeError):
                            pass

    return None


def is_explicit_confirmation(text):
    text = text.strip().lower()

    approved = [
        r"yes",
        r"yes, confirm",
        r"confirm",
        r"confirm and place my order",
        r"place my order",
        r"proceed with the order",
    ]

    return any(re.fullmatch(pattern, text) for pattern in approved)


async def main():

    token = input("Paste your JWT token: ").strip()

    agent = await build_agent(token)

    headers = {"Authorization": f"Bearer {token}"}

    async with httpx.AsyncClient(timeout=30) as client:

        response = await client.get(
            f"{BACKEND_URL}/api/profile",
            headers=headers
        )
        response.raise_for_status()
        user_profile = response.json()

        print("\n[USER PROFILE]")
        print({
            "diet": user_profile["diet"],
            "allergens": user_profile["allergens"],
            "city": user_profile["city"],
            "budget": user_profile["budget"]
        })

        print("\nTwiggy Genie is ready!")
        print("Type 'exit' to stop.\n")

        conversation = []
        pending_preview = None

        while True:

            user_input = input("You: ").strip()

            if user_input.lower() == "exit":
                break

            # Normalize input to ignore punctuation differences.
            normalized_input = re.sub(
                r"[^\w\s]",
                "",
                user_input.lower()
            ).strip()

            # Handle explicit rejection before sending to the LLM.
            if pending_preview and normalized_input in [
                "no",
                "no wait",
                "cancel",
                "dont place the order",
                "do not place the order"
            ]:
                pending_preview = None
                conversation = []

                print("\n[CHECKOUT CANCELLED]")
                print("No order has been placed.")
                continue

            conversation.append({
                "role": "user",
                "content": f"""
User profile:
{user_profile}

User request:
{user_input}

Use the profile for recommendations.
Inspect menus before recommending dishes.
Exclude allergens.
Never attempt to place an order yourself.
"""
            })

            message_count = len(conversation)

            response = await agent.ainvoke({
                "messages": conversation
            })

            new_messages = response["messages"][message_count:]

            conversation = response["messages"]

            # Extract only a preview generated in this turn.
            preview = extract_preview(new_messages)

            if preview:
                pending_preview = preview

            print("\n--- Agent Execution ---")

            for message in new_messages:

                if message.type == "ai" and message.tool_calls:
                    for call in message.tool_calls:
                        print(f"\n[TOOL CALL] {call['name']}")
                        print("[ARGUMENTS]", call["args"])

                elif message.type == "tool":
                    print(f"\n[TOOL RESULT] {message.name}")
                    print(message.content)

                elif message.type == "ai" and message.content:
                    print("\n[TWIGGY GENIE]")
                    print(message.content)

            print()


if __name__ == "__main__":
    asyncio.run(main())