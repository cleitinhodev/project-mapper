"""Release checks require every optional adapter and a synchronized manifest."""
from pathlib import Path
import sys
import json

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from project_mapper import __version__, languages, web
from project_mapper.cli import COMMANDS
from project_mapper.server import create_server

for lang in set(languages.SUFFIX.values()):
    languages.parser(lang)
for lang in ("js", "ts", "tsx"):
    web.parser(lang)
create_server(root)
manifest = json.loads((root / "tool.json").read_text())
assert set(COMMANDS + ["remember", "recall", "forget"]) == set(manifest["commands"])
assert manifest["version"] == __version__
assert manifest["portable_argv"][1] == f"project-mapper-{__version__}.pyz"
print("All adapters available")
