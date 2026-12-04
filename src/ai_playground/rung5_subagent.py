import time
from collections import defaultdict

from google.genai import errors, types

from ai_playground.rung3_many_tools import MODEL, client, declarations, run_tool

TOTALS: dict[str, list[int]] = defaultdict(lambda: [0, 0])

def call_model(history: list[types.Content], config: types.GenerateContentConfig):
    for attempt in range(4):
        try:
            return client.models.generate_content(model=MODEL, contents=history, config=config)
        except errors.APIError as e:
            if e.code in (429, 500, 503) and attempt < 3:
                wait = 2 * 2**attempt
                print(f"    (model returned {e.code}; retrying in {wait}s)")
                time.sleep(wait)
            else:
                raise

def agent_loop(name: str, task: str, config, tool_runner, max_steps: int = 6) -> str:
    """Your rung 4 loop made reusable: any instructions, any tools."""
    print(f"[{name} task: {task}]")
    history = [types.Content(role="user", parts=[types.Part(text=task)])]

    for step in range(1, max_steps + 1):
        response = call_model(history, config)
        u = response.usage_metadata
        tokens_in = u.prompt_token_count or 0
        tokens_out = (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)
        TOTALS[name][0] += tokens_in
        TOTALS[name][1] += tokens_out
        print(f"[{name} step {step}] tokens in={tokens_in}, out={tokens_out}")

        if not response.function_calls:
            return response.text

        history.append(response.candidates[0].content)
        parts = []
        for call in response.function_calls:
            result = tool_runner(call.name, dict(call.args))
            print(f"[{name}]    tool {call.name}({dict(call.args)}) -> {str(result)[:120]}")
            parts.append(types.Part.from_function_response(name=call.name, response=result))
        history.append(types.Content(role="user", parts=parts))

    return f"{name} stopped: step limit reached."

by_name = {d.name: d for d in declarations}

researcher_config = types.GenerateContentConfig(
    system_instruction=(
        "You research the team's notes. Search as many times as you need and then reply "
        "with a short summary of the relevant facts, quoting the notes. "
        "Report only what the notes say; if they don't cover something, say so."
    ),
    tools=[types.Tool(function_declarations=[by_name["search_notes"]])],
)

def researcher_tools(name: str, args: dict) -> dict:
    if name != "search_notes":
        return {"error": f"You only have search_notes, not {name!r}."}
    return run_tool(name, args)

ask_researcher = types.FunctionDeclaration(
    name="ask_researcher",
    description=(
        "Hand a question about team rules, schedules or policies to a research assistant. "
        "It searches the team notes and returns a short summary with quotes. "
        "It cannot see this conversation, so include every detail it needs in the question."
    ),
    parameters_json_schema={
        "type": "object",
        "properties": {"question": {"type":"string", "description": "The full, self-contained question."}},
        "required": ["question"],
    }
)

main_config = types.GenerateContentConfig(
    system_instruction=(
        "You are a team assistant. For anything about team rules or schedules, use ask_researcher. "
        "Use calculate for arithmetic and get_time for current times. Answer briefly."
        # "Never guess a number. If a calculation needs a value from the team notes, "
        # "call ask_researcher first and wait for its answer before calling calculate."
    ),
    tools=[types.Tool(function_declarations=[by_name["calculate"], by_name["get_time"], ask_researcher])],
)

def main_tools(name: str, args: dict) -> dict:
    if name == "ask_researcher":
        summary = agent_loop("researcher", args.get("question", ""), researcher_config, researcher_tools, max_steps=4)
        return {"summary": summary}
    if name == "search_notes":
        return {"error": "Use ask_reasearcher for anything in the team notes."}
    return run_tool(name, args)

if __name__ == "__main__":
    task = "What are the team's rules on deploys and dinners? And what's the dinner budget for 8 people?"
    answer = agent_loop("main", task, main_config, main_tools)
    print("\nANSWER:", answer)
    print("\nTokens total by agent:")
    for agent, (t_in, t_out) in TOTALS.items():
        print(f"    {agent:<11} in={t_in} out={t_out}")