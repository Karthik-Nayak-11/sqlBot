"""
API routes for the SQL chatbot V2.
"""

import time
import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from data_store import data_store
from llm_service import generate_response
from sql_safety import validate_sql
from schema_introspect import get_table_count, get_relationship_count

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


# --- Request / Response Models ---

class ScopeModel(BaseModel):
    case_id: Optional[str] = None
    vendor_id: Optional[str] = None

class ChatRequest(BaseModel):
    message: str
    conversation_history: Optional[list[dict]] = None
    scope: Optional[ScopeModel] = None

class ChatResponse(BaseModel):
    success: bool
    assistant_reply: str
    sql_query: Optional[str] = None
    rows: Optional[list[dict]] = None
    columns: Optional[list[str]] = None
    total_count: Optional[int] = None
    returned_count: Optional[int] = None
    data_sources: list[str] = []
    suggested_questions: list[str] = []
    agent_checks: Optional[dict] = None
    process_path: Optional[dict] = None
    needs_clarification: bool = False
    clarification_message: Optional[str] = None
    diagnostics: Optional[dict] = None

class HealthResponse(BaseModel):
    status: str
    tables_loaded: int
    relationships: int
    total_rows: int


# --- Endpoints ---

@router.get("/health", response_model=HealthResponse)
async def health():
    total_rows = sum(
        info.get("row_count", 0) for info in data_store.manifest.values()
    )
    return HealthResponse(
        status="ok" if data_store.is_loaded else "not_loaded",
        tables_loaded=get_table_count(),
        relationships=get_relationship_count(),
        total_rows=total_rows,
    )


@router.post("/sql-chat", response_model=ChatResponse)
async def sql_chat(req: ChatRequest):
    """Main chat endpoint: uses Self-Healing LLM Loop for robust SQL generation."""
    start_time = time.time()

    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    if not data_store.is_loaded:
        raise HTTPException(status_code=503, detail="Data not loaded yet")

    max_retries = 2
    last_error = None
    llm_result = {}

    for attempt in range(max_retries):
        logger.info(f"LLM Generation Attempt {attempt + 1}")
        # 1. Generate LLM response
        scope = req.scope.model_dump() if req.scope else None
        llm_result = generate_response(
            message=req.message,
            conversation_history=req.conversation_history,
            scope=scope,
            last_db_error=last_error,
        )

        # Handle hard errors from LLM connection
        if "error" in llm_result:
            return ChatResponse(
                success=False,
                assistant_reply=llm_result["assistant_reply"],
                data_sources=llm_result.get("data_sources", []),
                suggested_questions=llm_result.get("suggested_questions", []),
                diagnostics={"error": llm_result["error"], "elapsed_ms": _elapsed(start_time)},
            )

        # Handle clarification needed
        if llm_result.get("needs_clarification"):
            return ChatResponse(
                success=True,
                assistant_reply=llm_result.get("clarification_message", llm_result["assistant_reply"]),
                data_sources=llm_result.get("data_sources", []),
                suggested_questions=llm_result.get("suggested_questions", []),
                needs_clarification=True,
                clarification_message=llm_result.get("clarification_message"),
                diagnostics={"elapsed_ms": _elapsed(start_time)},
            )

        # 2. Validate display SQL via AST
        sql_query = llm_result.get("sql_query")
        if not sql_query:
            # If there's no SQL, just return the chat explaining what happened
            return ChatResponse(
                success=True,
                assistant_reply=llm_result["assistant_reply"],
                data_sources=llm_result.get("data_sources", []),
                suggested_questions=llm_result.get("suggested_questions", []),
                diagnostics={"elapsed_ms": _elapsed(start_time)},
            )

        is_valid, validated_sql_or_error = validate_sql(sql_query)
        if not is_valid:
            logger.warning(f"Display SQL AST blocked: {validated_sql_or_error}")
            last_error = f"AST Safety Validation Failed: {validated_sql_or_error}"
            continue  # Triggers self-healing loop

        # 3. Execute Valid SQL
        sql_query = validated_sql_or_error
        result = data_store.execute_sql(sql_query)

        if "error" in result:
            logger.warning(f"SQLite execution failed: {result['error']}")
            last_error = result["error"]
            continue  # Triggers self-healing loop

        rows = result.get("rows", [])
        
        # 4. Synthesis Pass
        from llm_service import analyze_data_results
        synthesis = analyze_data_results(
            question=req.message,
            sql_query=sql_query,
            rows=rows
        )
        
        # Replace the first-pass generated wrapper text with the deep synthesis
        assistant_reply = synthesis.get("business_explanation") if synthesis.get("business_explanation") else llm_result["assistant_reply"]
        agent_checks = synthesis.get("agent_checks")
        process_path = synthesis.get("process_path")

        # SUCCESS
        return ChatResponse(
            success=True,
            assistant_reply=assistant_reply,
            sql_query=sql_query,
            rows=rows,
            columns=result.get("columns"),
            total_count=result.get("total_count"),
            returned_count=result.get("returned_count"),
            data_sources=llm_result.get("data_sources", []),
            suggested_questions=llm_result.get("suggested_questions", []),
            agent_checks=agent_checks,
            process_path=process_path,
            needs_clarification=False,
            diagnostics={"retries": attempt, "elapsed_ms": _elapsed(start_time)},
        )

    # 4. If all retries exhausted, return the final error
    return ChatResponse(
        success=False,
        assistant_reply=f"I attempted to construct the query, but encountered insurmountable database errors. Please refine the question. Error details: `{last_error}`",
        sql_query=llm_result.get("sql_query"),
        data_sources=llm_result.get("data_sources", []),
        suggested_questions=llm_result.get("suggested_questions", []),
        diagnostics={"execution_error": last_error, "elapsed_ms": _elapsed(start_time)},
    )


@router.get("/tables")
async def list_tables():
    """List all available tables and their metadata."""
    return {
        "tables": [
            {
                "name": name,
                "row_count": info.get("row_count", 0),
                "column_count": len(info.get("columns", [])),
                "source_file": info.get("source_file", ""),
            }
            for name, info in data_store.manifest.items()
        ]
    }


@router.get("/schema")
async def get_schema():
    """Get full schema metadata."""
    return {
        "manifest": data_store.manifest,
        "table_count": get_table_count(),
        "relationship_count": get_relationship_count(),
    }


def _elapsed(start_time: float) -> int:
    return int((time.time() - start_time) * 1000)
