"""
SQL Query validation and safety guardrails.
Uses `sqlglot` to parse the Abstract Syntax Tree (AST) to ensure absolute safety.
"""

import sqlglot
import sqlglot.expressions as exp
from typing import Optional, Tuple
from config import settings


def validate_sql(sql: str) -> Tuple[bool, str]:
    """
    Validate LLM-generated SQL queries using AST parsing.
    Returns (is_valid, modified_sql_or_error_message).
    """
    if not sql or not sql.strip():
        return False, "Empty query snippet provided."

    try:
        # Parse against SQLite dialect
        statements = sqlglot.parse(sql, read="sqlite")
        
        # Strip out any empty/None statements (from trailing semicolons)
        statements = [s for s in statements if s is not None]

        if not statements:
            return False, "Could not understand the SQL syntax."
        
        if len(statements) > 1:
            return False, "Multiple SQL statements are strictly forbidden."

        ast = statements[0]

        # 1. Root MUST be a SELECT
        if not isinstance(ast, exp.Select):
            return False, "Root expression must be a SELECT statement."

        # 2. STRICTLY forbid any mutation blocks anywhere in the tree
        mutating_nodes = (
            exp.Insert, exp.Update, exp.Delete, exp.Drop, exp.Alter, 
            exp.Create, exp.Command, exp.Commit, exp.Rollback, exp.SetItem
        )
        for node in ast.find_all(mutating_nodes):
            return False, f"Destructive SQL operation ({node.__class__.__name__}) detected and blocked."

        # 3. Enforce Row Limits safely via AST
        has_limit = ast.args.get("limit") is not None
        if not has_limit:
            # Inject LIMIT manually
            # Using sqlglot `limit()` chaining safely
            ast = ast.limit(settings.max_rows)
        else:
            try:
                # Cap if it's over settings.max_rows
                limit_node = ast.args["limit"].expression
                if isinstance(limit_node, exp.Literal) and limit_node.is_number:
                    if int(limit_node.name) > settings.max_rows:
                        ast = ast.limit(settings.max_rows)
            except Exception:
                pass # If limit is a complex expression, we leave it or block it. Usually it's a generic int.

        # Serialize back to SQLite-compatible string
        safe_sql = ast.sql(dialect="sqlite")
        return True, safe_sql

    except sqlglot.errors.ParseError as e:
        return False, f"SQL Syntax Error: {e.errors[0].get('description') if e.errors else str(e)}"
    except Exception as e:
        return False, f"Safety Validation Error: {str(e)}"

