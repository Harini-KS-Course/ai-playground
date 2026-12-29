from fastapi import FastAPI, HTTPException
from google.genai import errors
from pydantic import BaseModel, Field
from dataclasses import asdict
import json

from ai_playground.rung4_agent_loop import run_agent

app = FastAPI(title="Team assistant agent")

class AskRequest(BaseModel):
    task: str = Field(min_length=1, max_kength=2000, description="What you want the agent to do.")
    max_steps: int = Field(default=6, ge=1, le=8, description="Step limit for this request.")

class AskResponse(BaseModel):
    answer: str
    steps: int
    tokens_in: int
    tokens_out: int
    stop_reason: str
    tools_used: list[str]

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest) -> AskResponse:
    try:
        result = run_agent(request.task, max_steps=request.max_steps)
        print(json.dumps({"event": "ask", **asdict(result)}))
    except errors.APIError as e:
        raise HTTPException(status_code=503, detail=f"Model unavailable ({e.code}). Try again shortly.")
    return AskResponse(**asdict(result))