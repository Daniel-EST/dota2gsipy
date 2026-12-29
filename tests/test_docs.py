import re
import subprocess
import sys
from pathlib import Path

import pytest

import dota2gsipy
from dota2gsipy import GSIServer

ROOT = Path(__file__).parent.parent
PAGES = sorted([*(ROOT / "docs").glob("*.md"), ROOT / "README.md", ROOT / "examples" / "README.md"])
REPOSITORY = "https://github.com/Daniel-EST/dota2gsipy/blob/master/"

sys.path.insert(0, str(ROOT / "scripts"))
from generate_reference import GROUPS, OUTPUT, generate  # noqa: E402


def anchors(page: Path) -> set[str]:
    headings = re.findall(r"^#+ (.+)$", page.read_text(encoding="utf-8"), re.MULTILINE)
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


def test_reference_is_up_to_date() -> None:
    assert OUTPUT.read_text(encoding="utf-8") == generate(), (
        "Run: uv run scripts/generate_reference.py"
    )


def test_reference_covers_every_class() -> None:
    documented = {name for group in GROUPS.values() for name in group}
    classes = {name for name in dota2gsipy.__all__ if isinstance(getattr(dota2gsipy, name), type)}
    assert classes - {"GSIServer"} == documented


def test_server_page_covers_every_member() -> None:
    text = (ROOT / "docs" / "server.md").read_text(encoding="utf-8")
    table = text[text.index("## All methods") : text.index("## Errors")]
    documented = set(re.findall(r"^\| `(\w+)", table, re.MULTILINE))
    assert documented == {name for name in vars(GSIServer) if not name.startswith("_")}


@pytest.mark.parametrize("page", PAGES, ids=lambda page: str(page.relative_to(ROOT)))
def test_links_work(page: Path) -> None:
    for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
        if link.startswith(REPOSITORY):
            target = ROOT / link.removeprefix(REPOSITORY)
        elif link.startswith("https://"):
            continue
        else:
            target = page.parent / link if not link.startswith("#") else Path(f"{page}{link}")
        path, _, anchor = str(target).partition("#")
        assert Path(path).exists(), link
        assert not anchor or anchor in anchors(Path(path)), link


def test_python_snippets_type_check(tmp_path: Path) -> None:
    for page in PAGES:
        text = page.read_text(encoding="utf-8")
        for number, code in enumerate(re.findall(r"```python\n(.*?)```", text, re.DOTALL)):
            # The migration guide shows the old interface, and some snippets continue others.
            if "start_server" not in code and "import" in code:
                (tmp_path / f"{page.parent.name}_{page.stem}_{number}.py").write_text(code)
    assert len(list(tmp_path.iterdir())) >= 10
    result = subprocess.run(
        [sys.executable, "-m", "mypy", "--strict", "--cache-dir", tmp_path / "cache", tmp_path],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
