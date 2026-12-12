"""Цикл агента ЛР 1, у якому середовищем стала база знань."""

import time
from collections.abc import Callable

from kb.tools import KnowledgeTools

from .errors import ConfigError, DecisionError, LLMCallError
from .reasoning import get_decision
from .state import AgentState
from .validator import validate_decision

# 8 кроків: порівняння трьох тем – три пошуки, можливо одне читання нотатки, finish
# і запас на одне переформулювання після NOT_FOUND або відхилене рішення.
MAX_STEPS = 8
MAX_LLM_CALLS = 10
MAX_OBSERVATION_CHARS = 6000     # довгі спостереження обрізаємо: економія токенів

DecideFn = Callable[[str, list[str], int, int], dict]


def execute_action(decision: dict, state: AgentState, tools: KnowledgeTools) -> str | None:
    """Dispatcher: перевірене рішення -> виклик методу бази знань."""
    action, args = decision["action"], decision["arguments"]
    if action == "search_knowledge":
        state.actions += 1
        return tools.search_knowledge(args["query"], args.get("tag"))
    if action == "read_note":
        state.actions += 1
        return tools.read_note(args["path"])
    if action == "finish":
        state.final_answer = args["answer"]
        state.finished = True
        state.stop_reason = "finish"
        return None
    raise DecisionError(f"no handler for action {action!r}")


def print_step(record: dict) -> None:
    print(f"\nSTEP {record['step']}")
    print(f"  ACTION:      {record['action']} {record['arguments'] or ''}")
    if record.get("decision_summary"):
        print(f"  DECISION:    {record['decision_summary']}")
    if record["observation"] is not None:
        first = record["observation"].splitlines()[0][:110]
        print(f"  OBSERVATION: {first} ... ({len(record['observation'])} chars)")


def _stop(state: AgentState, reason: str, message: str) -> None:
    state.finished, state.stop_reason, state.final_answer = True, reason, message


def run_agent(goal: str, tools: KnowledgeTools, decide: DecideFn = get_decision,
              max_steps: int = MAX_STEPS, max_llm_calls: int = MAX_LLM_CALLS,
              verbose: bool = True) -> AgentState:
    state = AgentState(goal=goal)

    while not state.finished:
        if state.step >= max_steps:                      # EVALUATE (бюджет)
            _stop(state, "max_steps", f"Агент зупинився: вичерпано ліміт кроків ({max_steps}) "
                                      "без фінальної відповіді.")
            break
        if state.llm_calls >= max_llm_calls:
            _stop(state, "max_llm_calls", f"Агент зупинився: вичерпано ліміт викликів моделі ({max_llm_calls}).")
            break

        record: dict = {"step": state.step + 1}
        decision: dict | None = None
        started = time.perf_counter()
        try:
            state.llm_calls += 1                         # OBSERVE + REASON
            decision = decide(state.goal, state.observations, state.step + 1, max_steps)
        except LLMCallError as exc:
            print(f"\nLLM CALL FAILED ({state.llm_calls}/{max_llm_calls}): {exc}")
            time.sleep(2)
            continue
        except ConfigError as exc:
            _stop(state, "config_error", f"Агент зупинився: {exc}")
            break
        except DecisionError as exc:
            state.step += 1
            observation = f"ERROR: {exc}"
            record.update(action="rejected", arguments=None, decision_summary="", rejected=None)
        else:
            state.step += 1
            try:
                validate_decision(decision)                  # VALIDATE
                observation = execute_action(decision, state, tools)   # ACT
                record.update(action=decision["action"], arguments=decision["arguments"],
                              decision_summary=decision.get("decision_summary", ""))
            except DecisionError as exc:
                observation = f"ERROR: {exc}"
                record.update(action="rejected", arguments=None, decision_summary="", rejected=decision)

        if observation is not None and len(observation) > MAX_OBSERVATION_CHARS:
            observation = observation[:MAX_OBSERVATION_CHARS] + "\n[...truncated]"
        record["observation"] = observation
        record["seconds"] = round(time.perf_counter() - started, 2)
        state.trace.append(record)
        if observation is not None:
            state.observations.append(observation)       # UPDATE STATE
        if verbose:
            print_step(record)

    return state
