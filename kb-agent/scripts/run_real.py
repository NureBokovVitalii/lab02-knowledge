"""Усі запуски ЛР 2, що потребують Gemini, однією командою.

1) Індексація сховища моделями gemini-embedding-001 (768) і gemini-embedding-2 (768), кожна у
   своїй колекції; оцінювання hit@4, MRR, хибних прийнять → results/embeddings_<модель>.json.
2) Експеримент: 5 запитів типів A–E у режимах oneshot, rag, agent (з gemini-embedding-001)
   → results/experiment.csv, results/answers/*.md, traces/*.json; перевірка eval.citations для
   трасувань агента → results/citations.json.

Без ключа GEMINI_API_KEY скрипт нічого не імітує: повідомляє про це і завершується з кодом 2.
Запуск (з каталогу kb-agent): uv run python scripts/run_real.py   або   scripts\\run_real.cmd
"""

import csv
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

QUERIES = [
    ("A", "Скільки характеристик має модель якості продукту ISO/IEC 25010:2023?"),
    ("B", "Чим user story відрізняється від use case і коли застосовувати кожну?"),
    ("C", "Наведи всі характеристики окремої вимоги за ISO/IEC/IEEE 29148 і поясни кожну."),
    ("D", "Що таке PI Planning у SAFe?"),
    ("E", "Яке значення Must задано в прикладі Planguage для кнопки «Виконано»?"),
]
MODELS = [("gemini-embedding-001", "obsidian_kb_g001"), ("gemini-embedding-2", "obsidian_kb_g2")]


def with_retry(call, attempts: int = 6):
    """Повтор при 429/5xx. Повертає відповідь і час лише успішного виклику."""
    from google.genai import errors

    for i in range(attempts):
        t0 = time.perf_counter()
        try:
            return call(), time.perf_counter() - t0
        except errors.APIError as exc:
            if i == attempts - 1 or exc.code not in (429, 500, 503):
                raise
            print(f"  повтор {i + 1}: HTTP {exc.code}")
            time.sleep(15)


def main() -> int:
    if not (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        print("GEMINI_API_KEY не задано (kb-agent/.env). Запуски Gemini не виконано, даних не записано.")
        return 2
    from agent.loop import run_agent
    from baseline import one_shot_answer, rag_answer
    from eval.citations import check_citations
    from eval.eval_retrieval import SET_PATH, evaluate
    from kb.config import load_config
    from kb.embedder import GeminiEmbedder
    from kb.indexer import index_vault
    from kb.store import KnowledgeStore, make_client
    from kb.tools import KnowledgeTools
    from main import save_trace

    cfg = load_config()
    out = ROOT / "results"
    (out / "answers").mkdir(parents=True, exist_ok=True)
    client = make_client(ROOT / "chroma_data_gemini", None)
    cases = json.loads(SET_PATH.read_text(encoding="utf-8"))
    stores = {}
    for model, collection in MODELS:
        emb = GeminiEmbedder(model, 768)
        store = KnowledgeStore(emb, collection, client=client)
        rep = index_vault(cfg.vault_path, store, cfg.chunk_chars)
        res = evaluate(store, cases, 4, cfg.max_distance)
        res["index"] = str(rep)
        (out / f"embeddings_{model}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{model}: hit@4={res['hit_at_k']} MRR={res['mrr']} false accepts={res['out_of_scope_accepted']}")
        stores[model] = store

    tools = KnowledgeTools(stores["gemini-embedding-001"], cfg.vault_path, cfg.top_k, cfg.max_distance)
    rows, cites = [], {}
    for qtype, goal in QUERIES:
        for mode in ("oneshot", "rag", "agent"):
            e0 = tools.store.embedder.calls
            t0 = time.perf_counter()
            if mode == "oneshot":
                (answer, dt), llm, steps = with_retry(lambda: one_shot_answer(goal)), 1, ""
            elif mode == "rag":
                (answer, dt), llm, steps = with_retry(lambda: rag_answer(goal, tools)), 1, ""
            else:
                state = run_agent(goal, tools, verbose=False)
                answer, llm, steps = state.final_answer, state.llm_calls, state.step
                trace = save_trace(state, tools.store.embedder.calls - e0, "gemini")
                obs = [r["observation"] for r in state.trace if r["observation"]]
                dt = time.perf_counter() - t0
                cites[qtype] = {"trace": trace.name, **check_citations(answer, obs)}
            dt = round(dt, 2)
            (out / "answers" / f"{qtype}_{mode}.md").write_text(answer or "", encoding="utf-8")
            rows.append({"type": qtype, "query": goal, "mode": mode, "llm_calls": llm, "steps": steps,
                         "embedding_calls": tools.store.embedder.calls - e0, "seconds": dt,
                         "correctness_0_2": "", "hallucination": ""})
            print(f"{qtype} {mode}: {dt} s")
            time.sleep(15)  # ліміт безкоштовного рівня: 15 запитів на хвилину
    with open(out / "experiment.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    (out / "citations.json").write_text(json.dumps(cites, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved results/experiment.csv, results/citations.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
