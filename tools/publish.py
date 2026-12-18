"""Manual GitHub release job. Build reviewed snapshots in temporary folders."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from project_mapper import __version__

SERIES = {
    "0.3.0": "818e0b1a5a37a79f569ee1e16f54704e7be5d392",
    "0.4.0": "908e7c41dbb7ca0cde8e9f02c43e2afc848a064e",
    "0.5.0": "43306520c2b87529fc66dbfbf6d77608ce48ce50",
    "0.6.0": "8e6ec46366ed8fcdf849443ef724d9c901cd39d1",
    "0.7.0": "8021eec92ce0c098b901ea4ebea61c32a47dd04d",
    "0.8.0": "50250907990190fb2308d4eec930d67eeb6c82fa"
}


def run(*args, cwd=ROOT):
    subprocess.run(args, cwd=cwd, check=True)


def main():
    head = os.environ["GITHUB_SHA"]
    if os.environ["GITHUB_REF_NAME"] != "release/v" + __version__:
        raise SystemExit("Select the matching release branch")
    snapshots = dict(SERIES) if __version__ == "1.0.0" else {}
    snapshots[__version__] = head
    with tempfile.TemporaryDirectory() as temp:
        prepared = []
        for version, sha in snapshots.items():
            tag = "v" + version
            run("git", "merge-base", "--is-ancestor", sha, head)
            existing = subprocess.check_output(["git", "tag", "--list", tag], cwd=ROOT).strip()
            if existing:
                actual = subprocess.check_output(["git", "rev-list", "-n", "1", tag], cwd=ROOT, text=True).strip()
                if actual != sha:
                    raise SystemExit("Refusing to change an existing tag")
                run("gh", "release", "view", tag, "--json", "tagName")
                continue
            folder = Path(temp) / tag
            arc = folder.with_suffix(".snapshot.zip")
            run("git", "archive", "--format=zip", "-o", str(arc), sha)
            with zipfile.ZipFile(arc) as archive:
                archive.extractall(folder)
            run(sys.executable, "tools/release.py", cwd=folder)
            run("sha256sum", "-c", "SHA256SUMS", cwd=folder / "dist")
            notes = (folder / "CHANGELOG.md").read_text(encoding="utf8").split("\n# Project Mapper ")[0]
            (folder / "notes.md").write_text(notes, encoding="utf8")
            prepared.append((tag, sha, folder))
        for tag, sha, folder in prepared:
            run("gh", "release", "create", tag, *map(str, sorted((folder / "dist").iterdir())),
                "--target", sha, "--title", "Project Mapper " + tag,
                "--notes-file", str(folder / "notes.md"),
                "--latest=true" if sha == head else "--latest=false")


if __name__ == "__main__":
    main()
