import pytest

from kb.vault import iter_notes, parse_note, resolve_note_path, strip_wikilinks


def test_properties_and_links(vault):
    n = parse_note(vault, vault / "Специфікація" / "User story.md")
    assert n.tags == ["специфікація", "user-story", "agile"]
    assert "історія користувача" in n.aliases
    assert {"Критерії приймання та Gherkin", "Use case", "User story чи use case"} <= set(n.links)
    assert "source" in n.properties and len(n.content_hash) == 64


def test_service_dirs_are_skipped(vault):
    paths = [n.path for n in iter_notes(vault)]
    assert len(paths) == 7
    assert not any(p.startswith(("_templates", ".obsidian")) for p in paths)


def test_strip_wikilinks():
    assert strip_wikilinks("див. [[Use case|варіант]] і [[User story#Три C]]") == "див. варіант і User story"


@pytest.mark.parametrize("bad", ["../../etc/passwd", "../outside", "C:/Windows/win.ini", "/etc/passwd"])
def test_path_outside_vault_rejected(vault, bad):
    with pytest.raises((ValueError, FileNotFoundError)) as exc:
        resolve_note_path(vault, bad)
    if bad.startswith(".."):
        assert exc.type is ValueError


def test_resolve_by_title(vault):
    assert resolve_note_path(vault, "Use case").name == "Use case.md"
    assert resolve_note_path(vault, "[[Use case#Елементи варіанта використання]]").name == "Use case.md"
