import os
import fnmatch
import subprocess
import unicodedata
from pathlib import Path


RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[31m"
YELLOW = "\033[33m"


IGNORED_PUNCT = {
    "\u00ab",  # LEFT-POINTING DOUBLE ANGLE QUOTATION MARK
    "\u00bb",  # RIGHT-POINTING DOUBLE ANGLE QUOTATION MARK
    "\u060c",  # ARABIC COMMA
    "\u2026",  # HORIZONTAL ELLIPSIS
}

IGNORED_PATH_PATTERNS = (
    "strings.xml",
    "**/strings.xml",
    "**/*.po",
    "**/*.pot",
    "**/*.mo",
    "locale/**/*.json",
    "**/locale/**/*.json",
    "locales/**/*.json",
    "**/locales/**/*.json",
    "i18n/**/*.json",
    "**/i18n/**/*.json",
    "locale/**/*.yml",
    "**/locale/**/*.yml",
    "locales/**/*.yml",
    "**/locales/**/*.yml",
    "i18n/**/*.yml",
    "**/i18n/**/*.yml",
    "locale/**/*.yaml",
    "**/locale/**/*.yaml",
    "locales/**/*.yaml",
    "**/locales/**/*.yaml",
    "i18n/**/*.yaml",
    "**/i18n/**/*.yaml",
)


def is_binary(path: Path) -> bool:
    try:
        with path.open("rb") as f:
            return b"\0" in f.read(8192)
    except OSError:
        return True


def is_cjk(ch: str) -> bool:
    if ch.isascii():
        return False
    name = unicodedata.name(ch, "")
    return any(
        token in name for token in ("CJK", "HIRAGANA", "KATAKANA", "HANGUL", "BOPOMOFO")
    )


def line_has_cjk(line: str) -> bool:
    return any(is_cjk(ch) for ch in line)


def east_asian_punctuation(ch: str) -> bool:
    code = ord(ch)
    return (
        0x3000 <= code <= 0x303F or 0xFF01 <= code <= 0xFF60 or 0xFFE0 <= code <= 0xFFEF
    )


def suspicious(ch: str, all_nonascii: bool, line: str | None = None) -> bool:
    if ch.isascii():
        return False
    if ch in IGNORED_PUNCT:
        return False
    if all_nonascii:
        return True
    cat = unicodedata.category(ch)
    if (
        cat[0] == "P"
        and line is not None
        and line_has_cjk(line)
        and east_asian_punctuation(ch)
    ):
        return False
    if ch == "\u3000" and line is not None and line_has_cjk(line):
        return False
    return cat[0] == "P" or cat in {"Zs", "Cf"}


def describe(ch: str) -> str:
    code = f"U+{ord(ch):04X}"
    name = unicodedata.name(ch, "UNKNOWN")
    return f"{code} {name}"


def highlight_line(line: str, index: int) -> str:
    out = []
    for i, ch in enumerate(line.rstrip("\n")):
        if i == index:
            out.append(f"{RED}{BOLD}{ch}{RESET}")
        else:
            out.append(ch)
    return "".join(out)


def scan_text(text: str, path: str, all_nonascii: bool) -> int:
    hits = 0
    for lineno, line in enumerate(text.splitlines(True), 1):
        for col, ch in enumerate(line):
            if ch in {"\n", "\r"}:
                continue
            if not suspicious(ch, all_nonascii, line):
                continue
            hits += 1
            print(f"{path}:{lineno}:{col + 1}: {YELLOW}{describe(ch)}{RESET}")
            print(f"  {highlight_line(line, col)}")
    return hits


def scan_file(path: Path, base: Path, all_nonascii: bool) -> int:
    if not path.is_file() or is_binary(path) or is_ignored_path(path, base):
        return 0
    try:
        text = path.read_text(encoding="utf-8", errors="surrogateescape")
    except OSError:
        return 0
    try:
        display = str(path.relative_to(base))
    except ValueError:
        display = str(path)
    return scan_text(text, display, all_nonascii)


def walk_directory(root: Path) -> list[Path]:
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in filenames:
            files.append(Path(dirpath) / name)
    return files


def is_ignored_path(path: Path, base: Path) -> bool:
    try:
        rel = path.relative_to(base).as_posix()
    except ValueError:
        rel = path.as_posix()
    return any(fnmatch.fnmatchcase(rel, pattern) for pattern in IGNORED_PATH_PATTERNS)


def git_output(args: list[str], cwd: Path) -> list[str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=cwd,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        raise SystemExit(proc.stderr.strip() or "git command failed")
    return [entry for entry in proc.stdout.split("\0") if entry]


def git_root(start: Path) -> Path:
    proc = subprocess.run(
        ["git", "rev-parse", "--show-toplevel"],
        cwd=start,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        raise SystemExit(proc.stderr.strip() or f"{start} is not a git repository")
    return Path(proc.stdout.strip())


def git_files(repo: Path, commit: str | None) -> list[Path]:
    if commit:
        entries = git_output(["ls-tree", "-r", "--name-only", "-z", commit], repo)
    else:
        entries = git_output(
            ["ls-files", "-z", "--cached", "--others", "--exclude-standard"], repo
        )
    return [repo / entry for entry in entries]


def scope_for(root: Path, repo: Path) -> Path | None:
    try:
        return root.relative_to(repo)
    except ValueError:
        return None


def filter_scope(files: list[Path], scope: Path | None, repo: Path) -> list[Path]:
    if scope is None:
        return files
    target = repo / scope
    return [path for path in files if path == target or target in path.parents]


def candidate_files(
    root: Path, use_git: bool, commit: str | None
) -> tuple[Path, list[Path]]:
    if use_git or commit:
        repo = git_root(root)
        files = filter_scope(git_files(repo, commit), scope_for(root, repo), repo)
        return repo, files

    try:
        repo = git_root(root)
    except SystemExit:
        return root, walk_directory(root)

    if repo == root or repo in root.parents:
        files = filter_scope(git_files(repo, None), scope_for(root, repo), repo)
        return repo, files

    return root, walk_directory(root)


def read_text(path: Path) -> str | None:
    if not path.is_file() or is_binary(path):
        return None
    try:
        text = path.read_text(encoding="utf-8", errors="surrogateescape")
    except OSError:
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return None
    return text
