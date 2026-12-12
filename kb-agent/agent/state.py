"""Стан агента: структура даних, яку програма оновлює після кожної дії."""

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentState:
    """Знімок стану виконання агента на поточному кроці."""

    goal: str
    observations: list[str] = field(default_factory=list)
    trace: list[dict[str, Any]] = field(default_factory=list)
    step: int = 0            # номер ітерації циклу (обмежує MAX_STEPS)
    llm_calls: int = 0       # звернення до моделі, зокрема невдалі (обмежує MAX_LLM_CALLS)
    actions: int = 0         # виконані дії середовища (lookup, list); finish не рахується
    finished: bool = False
    final_answer: str | None = None
    stop_reason: str | None = None
