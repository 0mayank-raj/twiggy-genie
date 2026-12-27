from agent.llm import gemini_llm


def main():
    print("Testing Gemini...")

    response = gemini_llm.invoke(
        "Reply exactly: Gemini is working."
    )

    print("\nGemini Response:")
    print(response.content)

    print("\nMetadata:")
    print(response.response_metadata)


if __name__ == "__main__":
    main()