"""Валідатор і цикл агента з базою знань без звернень до LLM: рішення задає сценарій."""

import pytest

from agent.errors import DecisionError
from agent.loop import run_agent
from agent.rule_policy import rule_decide
from agent.validator import validate_decision
from eval.citations import check_citations


def scripted(decisions):
    queue = iter(decisions)
    return lambda goal, observations, step, max_steps: next(queue)


@pytest.mark.parametrize("decision", [
    {"action": "delete_note", "arguments": {"path": "x"}},
    {"action": "search_knowledge", "arguments": {}},
    {"action": "search_knowledge", "arguments": {"query": "x", "limit": "5"}},
    {"action": "read_note", "arguments": {"path": 7}},
])
def test_validator_rejects(decision):
    with pytest.raises(DecisionError):
        validate_decision(decision)


def test_validator_accepts_optional_tag():
    validate_decision({"action": "search_knowledge", "arguments": {"query": "INVEST", "tag": None}})


def test_search_read_finish(tools):
    decide = scripted([
        {"action": "search_knowledge", "arguments": {"query": "рівні мети варіанта використання"}},
        {"action": "read_note", "arguments": {"path": "Специфікація/Use case.md"}},
        {"action": "finish", "arguments": {"answer": "summary, user goal, subfunction [[Use case]]"}},
    ])
    state = run_agent("Які рівні мети?", tools, decide=decide, verbose=False)
    assert state.stop_reason == "finish" and state.llm_calls == 3 and state.actions == 2
    assert state.observations[0].startswith("<fragment")
    assert state.observations[1].startswith("<note")


def test_rejected_action_becomes_observation(tools):
    decide = scripted([
        {"action": "delete_note", "arguments": {"path": "Специфікація/Use case.md"}},
        {"action": "finish", "arguments": {"answer": "ok"}},
    ])
    state = run_agent("Тест", tools, decide=decide, verbose=False)
    assert state.observations[0].startswith("ERROR: unknown action")
    assert (tools.vault / "Специфікація" / "Use case.md").exists()


def test_max_steps(tools):
    def endless(*a):
        return {"action": "search_knowledge", "arguments": {"query": "INVEST"}}

    state = run_agent("Цикл", tools, decide=endless, max_steps=3, verbose=False)
    assert state.stop_reason == "max_steps" and state.step == 3


def test_rule_policy_trace_is_grounded(tools):
    state = run_agent("критерії приймання Given When Then", tools, decide=rule_decide, verbose=False)
    assert [r["action"] for r in state.trace] == ["search_knowledge", "read_note", "finish"]
    assert check_citations(state.final_answer, state.observations)["grounded"]


def test_citations_detect_invented_source():
    obs = ['<fragment source="[[User story#Три C]]" path="x">t</fragment>']
    res = check_citations("Факт [[User story#Три C]], вигадка [[Scrum#Спринт]]", obs)
    assert res == {"cited": 2, "valid": 1, "invalid": ["Scrum#Спринт"], "grounded": False}
