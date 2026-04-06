"""
Azure OpenAI LLM service layer.
Generates SQLite queries from natural language questions, handling self-healing loops.
"""

import json
import logging
from openai import AzureOpenAI
from tenacity import retry, wait_exponential, stop_after_attempt
from config import settings
from schema_introspect import build_schema_context

logger = logging.getLogger(__name__)

# Initialize Azure OpenAI client
client = None

def get_client() -> AzureOpenAI:
    global client
    if client is None:
        client = AzureOpenAI(
            azure_endpoint=settings.azure_openai_endpoint,
            api_key=settings.azure_openai_api_key,
            api_version=settings.azure_openai_api_version,
        )
    return client


SYSTEM_PROMPT = """You are an expert SAP data analyst assistant. You help users query SAP Procure-to-Pay (P2P) data.

You have access to a SQLite database with the following tables loaded from SAP.

{schema_context}

## Your Task
When the user asks a question:
1. Understand which tables and columns are needed
2. Generate a highly optimized SQLite SELECT query
3. Provide a clear, helpful explanation of the results

## Response Format
You MUST respond with valid JSON in this exact format:
{{
    "assistant_reply": "Your explanation of the answer in markdown format. Use bullet points and bold text.",
    "sql_query": "SELECT ... FROM ... -- Raw executable SQLite query",
    "data_sources": ["table1", "table2"],
    "suggested_questions": [
        "Follow-up question 1?",
        "Follow-up question 2?"
    ],
    "needs_clarification": false,
    "clarification_message": null
}}

## Important Rules
- ONLY use tables and columns that exist in the schema above.
- Always include data_sources listing the tables used.
- For aggregations (SUM, COUNT, AVG), ensure proper GROUP BY clauses.
- If the question is ambiguous, set needs_clarification to true and ask in clarification_message.
- All column names are lowercase with underscores.
- **NEVER** write INSERT, UPDATE, DELETE, or DROP statements. Read-only SELECTs only.
- If you receive a previous error message, FIX the SQL immediately.
"""

@retry(wait=wait_exponential(multiplier=1, min=2, max=10), stop=stop_after_attempt(3))
def _call_llm(messages: list) -> str:
    """Make the API call to Azure OpenAI with resiliency."""
    llm_client = get_client()
    response = llm_client.chat.completions.create(
        model=settings.azure_openai_deployment,
        messages=messages,
        temperature=0.1,
        max_tokens=2000,
        response_format={"type": "json_object"},
        timeout=30.0,
    )
    return response.choices[0].message.content


def generate_response(
    message: str,
    conversation_history: list[dict] = None,
    scope: dict = None,
    last_db_error: str = None,
) -> dict:
    """
    Generate a structured response from the LLM.
    Returns parsed JSON with sql_query, explanation, and suggestions.
    """
    try:
        get_client() # Force initialization test
    except Exception as e:
        logger.error(f"Failed to initialize Azure OpenAI client: {e}")
        return {
            "assistant_reply": f"**Configuration Error**: Cannot connect to AI service. Please ensure credentials are set in `backend/.env`.\n\nDetails: {str(e)}",
            "sql_query": None,
            "data_sources": [],
            "suggested_questions": [],
            "needs_clarification": False,
            "error": str(e),
        }
        
    schema_context = build_schema_context()

    # Build messages
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(schema_context=schema_context)}
    ]

    # Add conversation history
    if conversation_history:
        for msg in conversation_history[-10:]:  # Last 10 messages for context
            messages.append({
                "role": msg.get("role", "user"),
                "content": msg.get("content", ""),
            })

    # Build user message with scope context
    user_content = message
    if scope and (scope.get("case_id") or scope.get("vendor_id")):
        scope_parts = []
        if scope.get("case_id"):
            scope_parts.append(f"Case ID scope: {scope['case_id']}")
        if scope.get("vendor_id"):
            scope_parts.append(f"Vendor/Supplier Number scope: {scope['vendor_id']}")
        if scope_parts:
            user_content = f"[Scope: {', '.join(scope_parts)}]\n\n{message}"

    if last_db_error:
        user_content = f"{user_content}\n\nWARNING - Your previous SQL query failed with this SQLite error: {last_db_error}\nPlease fix the hallucinated columns or syntax error and generate a new corrected SQL query."

    messages.append({"role": "user", "content": user_content})

    try:
        content = _call_llm(messages)
        result = json.loads(content)

        # Ensure required fields exist
        result.setdefault("assistant_reply", "I processed your query.")
        result.setdefault("sql_query", None)
        result.setdefault("data_sources", [])
        result.setdefault("suggested_questions", [])
        result.setdefault("needs_clarification", False)
        result.setdefault("clarification_message", None)

        logger.info(f"LLM response generated. Tables: {result['data_sources']}")
        return result

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse LLM JSON response: {e}")
        return {
            "assistant_reply": "I encountered an error processing your question. Please try rephrasing.",
            "sql_query": None,
            "data_sources": [],
            "suggested_questions": ["Can you rephrase your question?"],
            "needs_clarification": False,
            "error": str(e),
        }
    except Exception as e:
        logger.error(f"LLM error: {e}")
        return {
            "assistant_reply": f"Error connecting to AI service: {str(e)}",
            "sql_query": None,
            "data_sources": [],
            "suggested_questions": [],
            "needs_clarification": False,
            "error": str(e),
        }

ANALYSIS_PROMPT = """You are an expert SAP business analyst. The user asked a question, and we executed a SQL query against the database to get the exact data.

YOUR TASK: Provide your analysis in structured JSON exactly matching this format:

{{
  "business_explanation": "<A high-level executive summary of the data returned answering the user's question directly using bullet points and metrics. Make it understandable for clients/leadership. Do NOT just dump numbers. Explain the business meaning.>",
  "agent_checks": {{
    "answer": "Grounded on scoped database matches and relationship links. \\n**Recommended action:** Use this scoped result to investigate...",
    "checks": [
      {{ "label": "Missing context", "value": "Low risk", "level": "info" }},
      {{ "label": "Wrong assumption", "value": "Avoid taking action without confirming scope IDs", "level": "error" }}
    ]
  }},
  "process_path": {{
    "global_metrics": {{
      "path_name": "GLOBAL MOST COMMON PATH",
      "case_percentage": "100.0%",
      "confidence": "MEDIUM CONFIDENCE",
      "total_cases": 35,
      "date_range": "2023-01-01 - 2023-12-31",
      "e2e_days": "26.49 days",
      "exception_rate": "100.0%",
      "bottleneck": "Node 1 -> Node 2 (20d)",
      "golden_path": "100% follow golden path"
    }},
    "nodes": [
      {{ "id": 1, "name": "Invoice received in VIM", "type": "START", "color": "green", "metric": "Cases in: 35" }},
      {{ "id": 2, "name": "Invoice Exception Start", "type": "EXCEPTION", "color": "red", "metric": "E2E avg: 26.49d" }}
    ]
  }}
}}

Use bullet points in the business explanation. Analyze the data properly, identify bottlenecks, process paths, and solutions if applicable.
CRITICAL: If the user asks for a 'process path' or 'flow', generate the optional 'process_path' schema by simulating/calculating the flowchart nodes based on the SQL data rows provided. The 'color' options are 'green' (start), 'red' (exception/bottleneck), 'blue' (end), 'gray' (standard). Output only the primary process steps and the exception steps as nodes. If they don't explicitly mention process/flow, omit the 'process_path' key entirely.
DO NOT return markdown fences around the JSON, return purely raw parseable JSON.

USER QUESTION:
{question}

SQL QUERY EXECUTED:
{sql_query}

DATA RESULTS (up to 50 rows):
{data_rows}
"""

def analyze_data_results(question: str, sql_query: str, rows: list) -> dict:
    """Passes the raw SQLite results back to the LLM for deep business analysis returning dict with agent checks."""
    try:
        # Prevent context window blowout
        truncated_rows = rows[:50]
        data_str = json.dumps(truncated_rows, indent=2)

        messages = [
            {"role": "system", "content": "You are a senior SAP Procure-to-Pay business analyst."},
            {"role": "user", "content": ANALYSIS_PROMPT.format(
                question=question, 
                sql_query=sql_query, 
                data_rows=data_str
            )}
        ]

        llm_client = get_client()
        response = llm_client.chat.completions.create(
            model=settings.azure_openai_deployment,
            messages=messages,
            temperature=0.3,
            max_tokens=1500,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content
        return json.loads(content)

    except Exception as e:
        logger.error(f"Failed to generate synthesis analysis: {str(e)}")
        # Fallback
        return {
            "business_explanation": "The query executed successfully, but I was unable to dynamically analyze the results.",
            "agent_checks": None
        }

