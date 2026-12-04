import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
MODEL = os.environ["GEMINI_MODEL"]
client = genai.Client()

def calculate(a: float, b: float, op: str) -> dict:
    if op == "add":
        return {"result": a + b}
    if op == "subtract":
        return {"result": a - b}
    if op == "multiply":
        return {"result": a * b}
    if op == "divide":
        if b == 0:
            return {"error": "Cannot divide by zero. Tell the user and ask for a non-zero divisor."}
        return {"result": a / b}
    return {"error": f"Unknown op '{op}'. Use one of: add, subtract, multiply, divide."}

calculate_declaration = types.FunctionDeclaration(
    name="calculate",
    description=(
        "Do exact arithmetic on two numbers. Use this for any calculation"
        "instead of working it out yourself."
    ),
    parameters_json_schema={
        "type": "object",
        "properties": {
            "a": {"type": "number", "description": "The first number."},
            "b": {"type": "number", "description": "The second number."},
            "op": {
                "type": "string",
                "enum": ["add", "subtract", "multiply", "divide"],
                "description": "The operation to apply: a <op> b."
            },
        },
        "required": ["a", "b", "op"],
    },
)

config = types.GenerateContentConfig(
    tools=[types.Tool(function_declarations=[calculate_declaration])],
)

def show_usage(response: types.GenerateContentResponse) -> None:
    u = response.usage_metadata
    print(f"    [tokens in={u.prompt_token_count} out={u.candidates_token_count}]")

def ask(question: str) -> None:
    print(f"\n=== {question} ===")
    history = [types.Content(role="user", parts=[types.Part(text=question)])]

    response = client.models.generate_content(model=MODEL, contents=history, config=config)
    show_usage(response)

    if not response.function_calls:
        print("Model answered without the tool:", response.text)
        return

    call = response.function_calls[0]
    print(f"Model asked us to run: {call.name}({dict(call.args)})")

    result = calculate(**call.args)
    print("We ran it. Result:", result)

    history.append(response.candidates[0].content)
    history.append(
        types.Content(
            role="user",
            parts=[types.Part.from_function_response(name=call.name, response=result)],
        )
    )

    response = client.models.generate_content(model=MODEL, contents=history, config=config)
    show_usage(response)
    print("Final answer:", response.text)

if __name__ == "__main__":
    ask("What is 1234.5 multiplied by 987.65?")
    ask("What is 10 divided by 0?")
    ask("What is the capital of India?")