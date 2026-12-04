import os
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
MODEL = os.environ["GEMINI_MODEL"]
client = genai.Client()

NOTES = [
    "Team standup is at 11:30 Indian Time, Monday to Friday.",
    "The expense limit for a team dinner is 2000 INR per person.",
    "Production deploys are frozen from 20 December to 2 January."
]

def calculate(a, b, op: str) -> dict:
    try:
        a, b = float(a), float(b)
    except (TypeError, ValueError):
        return {"error": f"a and b must be numbers, got a={a!r}, b={b!r}."}
    ops = {"add": a + b, "subtract": a - b, "multiply": a * b}
    if op in ops:
        return {"result": ops[op]}
    if op == "divide":
        if b == 0:
            return {"error": "Cannot divide by zero. Ask the user for a non-zero divisor."}
        return {"result": a / b}
    return {"error": f"Unknown op {op!r}. Use one of:add, subtract, multiply, divide."}

def get_time(timezone: str) -> dict:
    try:
        now = datetime.now(ZoneInfo(timezone))
    except (ZoneInfoNotFoundError, ValueError):
        return {"error": f"Unknown timezone {timezone!r}. Use an IANA name like 'Europe/London'."}
    return {"timezone": timezone, "time": now.strftime("%A %H:%M")}

def search_notes(query: str) -> dict:
    words = query.lower().split()
    hits =[n for n in NOTES if any(w in n.lower() for w in words)]
    if not hits:
        return {"results": [], "hint": "No notes matched. Try a fewer or different keywords."}
    return {"results": hits}

TOOLS = {"calculate": calculate, "get_time": get_time, "search_notes": search_notes}

def run_tool(name: str, args: dict) -> dict:
    """The only place every tool call goes through. It never crashes."""
    tool = TOOLS.get(name)
    if tool is None:
        return {"error": f"No tool named {name!r}. Available tools: {', '.join(TOOLS)}."}
    try:
        return tool(**args)
    except TypeError as e:
        return {"error": f"Bad arguments for {name}: {e}"}
    except Exception as e:
        return {"error": f"{name} failed: {e}"}
    
declarations = [
    types.FunctionDeclaration(
        name="calculate",
        description="Do exact arithmetic on two numbers. Use this for any calculation.",
        parameters_json_schema={
            "type": "object",
            "properties": {
                "a": {"type": "number", "description": "The first number."},
                "b": {"type": "number", "description": "The second number."},
                "op": {"type": "string", "enum": ["add", "subtract", "multiply", "divide"]},
            },
            "required": ["a", "b", "op"],
        },
    ),
    types.FunctionDeclaration(
        name="get_time",
        description="Get the current day and time in one timezone.",
        parameters_json_schema={
            "type": "object",
            "properties": {
                "timezone": {
                    "type": "string", 
                    "description": "IANA timezone name, e.g. 'Europe/London' or 'Asia/Tokyo'."
                },
            },
            "required": ["timezone"],
        },
    ),
    types.FunctionDeclaration(
        name="search_notes",
        description=(
            "Search the team's notes (meeting times, expense rules, deploy policy). "
            "Use this before answering any question about the team rules or schedules."
        ),
        parameters_json_schema={
            "type": "object",
            "properties": { "query": {"type": "string", "description": "A few keywords."}},
            "required": ["query"],
        },
    ),
]

config = types.GenerateContentConfig(tools=[types.Tool(function_declarations=declarations)])

def ask(question: str) -> None:
    print(f"\n=== {question} ===")
    history = [types.Content(role="user", parts=[types.Part(text=question)])]
    response = client.models.generate_content(model=MODEL, contents=history, config=config)
    
    if not response.function_calls:
        print("Answered without tools:", response.text)
        return
    
    result_parts = []
    for call in response.function_calls:
        result = run_tool(call.name, dict(call.args))
        print(f"    tool: {call.name}({dict(call.args)} -> {result}")
        result_parts.append(types.Part.from_function_response(name=call.name, response=result))
        
    history.append(response.candidates[0].content)
    history.append(types.Content(role="user", parts=result_parts))
    response = client.models.generate_content(model=MODEL, contents=history, config=config)
    
    if response.function_calls:
        wanted = [c.name for c in response.function_calls]
        print(f"    The model wants MORE tools {wanted}, but this rung stops after one round.")
        print(" -> That's the problem rung 4's loop solves.")
    else:
        print("Final answer:", response.text)
        
if __name__ == "__main__":
    print("Direct tests of run_tool.")
    print(" ", run_tool("weather", {}))
    print(" ", run_tool("calculate", {"a": 1}))
    print(" ", run_tool("calculate", {"a": "ten", "b": 2, "op": "add"}))

    ask("What time is it in India and in Russia right now?")
    ask("Can we deploy to production on 27 December?")
    ask("Our team of 8 is having dinner. What is the most we can spend in total?")