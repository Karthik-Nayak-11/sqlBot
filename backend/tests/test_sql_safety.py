"""Tests for SQL safety guardrails."""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sql_safety import validate_display_sql, validate_query_instructions, enforce_row_limit


class TestDisplaySQLValidation:
    def test_allows_simple_select(self):
        ok, err = validate_display_sql("SELECT * FROM ekko")
        assert ok is True
        assert err is None

    def test_allows_select_with_where(self):
        ok, err = validate_display_sql("SELECT ebeln, lifnr FROM ekko WHERE lifnr = '123'")
        assert ok is True

    def test_allows_cte(self):
        ok, err = validate_display_sql("WITH cte AS (SELECT * FROM ekko) SELECT * FROM cte")
        assert ok is True

    def test_blocks_insert(self):
        ok, err = validate_display_sql("INSERT INTO ekko VALUES (1, 2)")
        assert ok is False
        assert "SELECT" in err or "INSERT" in err

    def test_blocks_update(self):
        ok, err = validate_display_sql("UPDATE ekko SET lifnr = '999'")
        assert ok is False

    def test_blocks_delete(self):
        ok, err = validate_display_sql("DELETE FROM ekko")
        assert ok is False

    def test_blocks_drop(self):
        ok, err = validate_display_sql("DROP TABLE ekko")
        assert ok is False

    def test_blocks_truncate(self):
        ok, err = validate_display_sql("TRUNCATE TABLE ekko")
        assert ok is False

    def test_blocks_alter(self):
        ok, err = validate_display_sql("ALTER TABLE ekko ADD COLUMN x INT")
        assert ok is False

    def test_allows_empty(self):
        ok, err = validate_display_sql("")
        assert ok is True

    def test_allows_none(self):
        ok, err = validate_display_sql(None)
        assert ok is True


class TestQueryInstructionValidation:
    def test_valid_simple(self):
        ok, err = validate_query_instructions({
            "primary_table": "ekko",
            "limit": 50
        })
        assert ok is True

    def test_missing_primary_table(self):
        ok, err = validate_query_instructions({"limit": 50})
        assert ok is False

    def test_enforces_max_limit(self):
        instructions = {"primary_table": "ekko", "limit": 9999}
        ok, err = validate_query_instructions(instructions)
        assert ok is True
        assert instructions["limit"] == 200

    def test_adds_missing_limit(self):
        instructions = {"primary_table": "ekko"}
        ok, err = validate_query_instructions(instructions)
        assert ok is True
        assert instructions["limit"] == 200

    def test_invalid_join_missing_table(self):
        ok, err = validate_query_instructions({
            "primary_table": "ekko",
            "joins": [{"left_on": "a", "right_on": "b"}]
        })
        assert ok is False

    def test_valid_join(self):
        ok, err = validate_query_instructions({
            "primary_table": "ekko",
            "joins": [{"table": "ekpo", "left_on": "ebeln", "right_on": "ebeln"}]
        })
        assert ok is True


class TestEnforceRowLimit:
    def test_adds_limit(self):
        inst = {"primary_table": "ekko"}
        result = enforce_row_limit(inst)
        assert result["limit"] == 200

    def test_caps_limit(self):
        inst = {"primary_table": "ekko", "limit": 500}
        result = enforce_row_limit(inst)
        assert result["limit"] == 200

    def test_keeps_small_limit(self):
        inst = {"primary_table": "ekko", "limit": 10}
        result = enforce_row_limit(inst)
        assert result["limit"] == 10
