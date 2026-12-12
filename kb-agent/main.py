import argparse
import json
import time
from pathlib import Path

from agent.loop import run_agent
from kb.tools import build_tools


def save_trace(state, embed_calls: int, decider: str) -> Path:
    Path("traces").mkdir(exist_ok=True)
    path = Path("traces") / f"trace_{time.strftime('%Y%m%d_%H%M%S')}_{decider}.json"
    payload = {"goal": state.goal, "decider": decider, "stop_reason": state.stop_reason,
               "steps": state.step, "llm_calls": state.llm_calls, "actions": state.actions,
               "embedding_calls": embed_calls, "final_answer": state.final_answer, "trace": state.trace}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="Агент з базою знань Obsidian + Chroma")
    parser.add_argument("goal", help="питання до бази знань у лапках")
    parser.add_argument("--mode", choices=["agent", "rag", "oneshot"], default="agent")
    parser.add_argument("--decider", choices=["gemini", "rules"], default="gemini",
                        help="rules – детермінована політика без LLM для офлайн-демонстрації циклу")
    args = parser.parse_args()

    started = time.perf_counter()
    if args.mode == "oneshot":
        from baseline import one_shot_answer
        print(one_shot_answer(args.goal))
        print(f"\n[one-shot] LLM calls: 1, time: {time.perf_counter() - started:.2f} s")
        return

    tools = build_tools()
    if args.mode == "rag":
        from baseline import rag_answer
        print(rag_answer(args.goal, tools))
        print(f"\n[rag] LLM calls: 1, embedding calls: {tools.store.embedder.calls}, "
              f"time: {time.perf_counter() - started:.2f} s")
        return

    if args.decider == "rules":
        from agent.rule_policy import rule_decide as decide
    else:
        from agent.reasoning import get_decision as decide
    state = run_agent(args.goal, tools, decide=decide)
    embed_calls = tools.store.embedder.calls
    label = "LLM calls" if args.decider == "gemini" else "policy calls (no LLM)"
    print("\nFINAL ANSWER:\n" + (state.final_answer or ""))
    print(f"\n[agent:{args.decider}] steps: {state.step}, {label}: {state.llm_calls}, "
          f"embedding calls: {embed_calls}, stop: {state.stop_reason}, "
          f"time: {time.perf_counter() - started:.2f} s")
    print(f"trace saved: {save_trace(state, embed_calls, args.decider).as_posix()}")


if __name__ == "__main__":
    main()
