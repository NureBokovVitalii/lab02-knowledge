"""Детермінована політика без LLM для офлайн-демонстрації циклу (--decider rules).

Це НЕ модель і не імітація відповідей Gemini. Правило: пошук за текстом мети →
читання нотатки першого фрагмента → finish, у якому дослівно перелічено отримані
фрагменти з їхніми посиланнями [[Нотатка#Розділ]]. Потрібна, щоб показати роботу
циклу, валідатора, диспетчера, бази знань і перевірки eval.citations без ключа API.
"""

import re

SOURCE = re.compile(r'<fragment source="(\[\[[^\]]+\]\])" path="([^"]+)"[^>]*>\n(.*?)\n</fragment>', re.S)


def rule_decide(goal: str, observations: list[str], step: int, max_steps: int) -> dict:
    if not observations:
        return {"action": "search_knowledge", "arguments": {"query": goal},
                "decision_summary": "Rule: search the knowledge base with the goal text."}
    frags = SOURCE.findall(observations[0])
    if not frags:
        return {"action": "finish",
                "arguments": {"answer": "У базі знань немає нотаток, достатньо близьких до запиту (NOT_FOUND)."},
                "decision_summary": "Rule: the search returned NOT_FOUND."}
    if len(observations) == 1:
        return {"action": "read_note", "arguments": {"path": frags[0][1]},
                "decision_summary": "Rule: read the note of the best fragment."}
    lines = [f"- {text.split(chr(10))[0][:220]} {src}" for src, _, text in frags]
    return {"action": "finish", "arguments": {"answer": "Знайдені фрагменти бази знань:\n" + "\n".join(lines)},
            "decision_summary": "Rule: fragments and the full note have been observed."}
