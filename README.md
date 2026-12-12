# lab02-knowledge

ЛР 2 «Підключення бази знань до AI-агента: сховище Obsidian і векторна база даних Chroma»,
варіант 1 – база знань «Інженерія вимог».

| Шлях | Що це |
|---|---|
| `../kb-vault/` (окремий архів `kb-vault.zip`) | сховище Obsidian: 18 нотаток у 4 папках |
| `kb-agent/kb/` | читання сховища, розбиття на фрагменти, ембединги (Gemini / all-MiniLM-L6-v2 / тестовий HashEmbedder), колекція Chroma, інкрементна індексація, дії `search_knowledge` і `read_note` |
| `kb-agent/eval/` | контрольний набір, hit@k і MRR, калібрування порогу, перевірка посилань `eval.citations` |
| `kb-agent/agent/` | цикл агента з ЛР 1 з новим простором дій |
| `kb-agent/scripts/run_real.*` | усі запуски з Gemini однією командою |
| `kb-agent/results/` | результати оцінювання пошуку (all-MiniLM-L6-v2) |
| `KB-CARD.md` | паспорт бази знань |

## Запуск

```bash
cd kb-agent
cp .env.example .env          # шлях до сховища, модель ембедингів, GEMINI_API_KEY
uv run pytest -q              # 28 тестів без мережі
uv run python -m kb.indexer   # інкрементна індексація
uv run python -m kb.search "Що означають літери INVEST?"
uv run python -m eval.eval_retrieval -k 4
uv run python main.py "Чим user story відрізняється від use case?"          # агент (Gemini)
uv run python main.py "..." --mode rag | --mode oneshot
uv run python main.py "..." --decider rules     # детермінована політика без LLM (демонстрація циклу)
uv run python -m eval.citations traces/<файл>.json
scripts\run_real.cmd                             # усі запуски з Gemini
```
