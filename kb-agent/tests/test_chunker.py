from kb.chunker import chunk_note, split_sections
from kb.vault import parse_note


def test_split_by_headings():
    body = "# A\nвступ\n## B\nтекст b\n### C\nтекст c\n## D\n```\n# не заголовок\n```\n"
    sections = split_sections(body)
    assert [h for h, _ in sections] == ["A", "A > B", "A > B > C", "A > D"]
    assert "# не заголовок" in sections[-1][1]


def test_chunks_have_context_and_stable_ids(vault):
    note = parse_note(vault, vault / "Специфікація" / "User story.md")
    chunks = chunk_note(note, 1200)
    assert chunks[0].id == "Специфікація/User story.md::0"
    assert all(c.embed_text.startswith("Нотатка: User story") for c in chunks)
    assert all("[[" not in c.embed_text for c in chunks)


def test_long_section_is_packed(vault):
    note = parse_note(vault, vault / "Специфікація" / "User story.md")
    small = chunk_note(note, 200)
    assert len(small) > len(chunk_note(note, 1200))
    assert all(len(c.text) <= 200 for c in small)
