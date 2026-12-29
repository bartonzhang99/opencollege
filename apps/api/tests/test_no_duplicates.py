"""Shared code lives in `src/shared/`. A copied function or class fails here."""

import ast
from collections import defaultdict
from pathlib import Path

SRC = Path(__file__).parents[1] / "src"
# Shorter functions are mostly one-line delegations, which are fine to repeat.
MIN_FUNCTION_SIZE = 250
MIN_CLASS_SIZE = 150

# Copies that are meant to stay separate, and why.
ALLOWED = {
    frozenset({"LogoutRequest", "RefreshRequest"}): "two endpoints that may take different fields later",
    frozenset({"TransferTrackerLinkDto", "TransferTrackerLinkResponse", "TransferSnapshotResponse"}): "the plan version goes away with /api/plan",
    frozenset({"CatalogCitation", "SourceCitation"}): "the stored form and the response form",
}

Definition = ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef


def _body(node: Definition) -> str:
    """The code of a definition, without its name or docstring."""
    statements = node.body[1:] if ast.get_docstring(node) else node.body
    return type(node).__name__ + "".join(ast.dump(statement) for statement in statements)


def _is_dto_and_response(places: list[Path]) -> bool:
    """A module's DTO may mirror the one response that is made from it."""
    if any(place.parts[0] != "modules" for place in places):
        return False
    modules = {place.parts[1] for place in places}
    layers = sorted(place.parts[2] for place in places)
    return len(modules) == 1 and layers == ["dtos", "responses"]


def _find_copies(root: Path) -> dict[frozenset[str], list[str]]:
    found: dict[str, list[tuple[Path, int, str]]] = defaultdict(list)
    for path in sorted(root.rglob("*.py")):
        name = path.relative_to(root)
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, Definition) or node.name == "__init__":
                continue
            body = _body(node)
            if len(body) >= (MIN_CLASS_SIZE if isinstance(node, ast.ClassDef) else MIN_FUNCTION_SIZE):
                found[body].append((name, node.lineno, node.name))
    return {
        frozenset(name for _, _, name in copies): [f"{place}:{line} {name}" for place, line, name in copies]
        for copies in found.values()
        if len(copies) > 1 and not _is_dto_and_response([place for place, _, _ in copies])
    }


def test_no_function_or_class_is_copied() -> None:
    copies = _find_copies(SRC)
    new = [places for names, places in copies.items() if names not in ALLOWED]
    assert not new, f"Move the shared part to src/shared/: {new}"
    assert set(ALLOWED) <= set(copies), "Remove entries from ALLOWED that are no longer copies"


def test_the_check_finds_a_dto_copied_into_another_module(tmp_path: Path) -> None:
    source = "@dataclass(frozen=True)\nclass TextDto:\n    en: str\n    zh_hans: str\n"
    for place in ("modules/one/dtos", "modules/two/dtos"):
        (tmp_path / place).mkdir(parents=True)
        (tmp_path / place / "plan.py").write_text(source)
    assert set(_find_copies(tmp_path)) == {frozenset({"TextDto"})}


def test_the_check_finds_a_renamed_copy(tmp_path: Path) -> None:
    body = "(raw):\n    items = [part.strip() for part in raw.split(',')]\n    return sorted({item for item in items if item})\n"
    (tmp_path / "a.py").write_text(f"def first{body}")
    (tmp_path / "b.py").write_text(f"def second{body}")
    assert set(_find_copies(tmp_path)) == {frozenset({"first", "second"})}
