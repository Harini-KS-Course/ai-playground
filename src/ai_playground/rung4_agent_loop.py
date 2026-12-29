import time

from google.genai import errors, types
from dataclasses import dataclass, field

from ai_playground.rung3_many_tools import MODEL, client, declarations, run_tool

@dataclass
class AgentResult:
    answer: str
    steps: int
    tokens_in: int
    tokens_out: int
    stop_reason: str
    tools_used: list[str] = field(default_factory=list)

SYSTEM_PROMPT = (
    "You are a helpful team assistant. Use tools for facts and arithmetic;"
    "never guess team rules or do math in your head. "
    "When you have enough information, answer briefly and say which notes you used."
)

config = types.GenerateContentConfig(
    system_instruction=SYSTEM_PROMPT,
    tools=[types.Tool(function_declarations=declarations)],
)

def call_model(history: list[types.Content]) -> types.GenerateContentResponse:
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

def run_agent(task: str, max_steps: int = 6) -> AgentResult:
    print(f"\n=== {task} (max {max_steps} steps) ===")
    history = [types.Content(role="user", parts=[types.Part(text=task)])]
    total_in = total_out = 0
    tools_used: list[str] = []

    for step in range(1, max_steps + 1):
        response = call_model(history)

        u = response.usage_metadata
        tokens_in = u.prompt_token_count or 0
        tokens_out = (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)
        total_in += tokens_in
        total_out += tokens_out
        print(f"[step {step}] tokens in={tokens_in} out={tokens_out}")

        if not response.function_calls:
            print(f"[done] {step} step(s), total tokens in={total_in} out={total_out}")
            return AgentResult(response.text or "", step, total_in, total_out, "done", tools_used)

        history.append(response.candidates[0].content)
        result_parts = []
        for call in response.function_calls:
            tools_used.append(call.name)
            result = run_tool(call.name, dict(call.args))
            print(f"    tool {call.name}({dict(call.args)}) -> {result}")
            result_parts.append(types.Part.from_function_response(name=call.name, response=result))
        history.append(types.Content(role="user", parts=result_parts))
        
    print(f"[stopped] hit the step limit, total tokens in={total_in} out={total_out}")
    return AgentResult("Sorry, I couldn't finish that within my step limit.", max_steps, total_in, total_out, "step_limit", tools_used)

if __name__ == "__main__":
    tasks = [
        "Our team of 8 is having a dinner. What's the most we can spend in total?",
        "What time is it in India right now, and has today's standup already happened?",
    ]
    for task in tasks:
        print("ANSWER:", run_agent(task).answer)

    print("ANSWER:", run_agent(tasks[0], max_steps=1).answer)