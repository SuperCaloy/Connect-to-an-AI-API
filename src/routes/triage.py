from __future__ import annotations

from fastapi import APIRouter, Request

from src.llm.schema import TriageOutput, TriageRequest
from src.llm.service import TriageService

router = APIRouter()


@router.post("/triage", response_model=TriageOutput)
def triage(request: TriageRequest, http_request: Request) -> TriageOutput:
    state = http_request.app.state
    service = TriageService(state.settings, state.llm_client, log_sink=state.log_sink)
    return service.run(request.text)
