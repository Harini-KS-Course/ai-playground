import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
MODEL = os.environ["GEMINI_MODEL"]
client = genai.Client()

def show_usage(response: types.GenerateContentResponse) -> None:
    u = response.usage_metadata
    print(f"    [tokens in={u.prompt_token_count} out={u.candidates_token_count}]")

def part_a_one_call() -> None:
    print("=== Part A: one call ===")
    response = client.models.generate_content(
        model=MODEL,
        contents="In two sentenses, what is an AI agent?",
    )
    print(response.text)
    show_usage(response)

def part_b_no_history() -> None:
    print("\n=== Part B: two calls, no history ===")
    client.models.generate_content(model=MODEL, contents="My name is Harini.")
    response = client.models.generate_content(model=MODEL, contents="What is my name?")
    print(response.text)
    show_usage(response)

def part_c_with_history() -> None:
    print("\n=== Part C: we keep the history and resend it ===")
    history: list[types.Content] = []

    for text in ["My name is Harini.", "I'm learning to build agents.", "What is my name, and what am I learning?"]:
        history.append(types.Content(role="user", parts=[types.Part(text=text)]))
        response = client.models.generate_content(model=MODEL, contents=history)
        history.append(response.candidates[0].content)
        print(f"> {text}\n{response.text}")
        show_usage(response)

if __name__ == "__main__":
    part_a_one_call()
    part_b_no_history()
    part_c_with_history()