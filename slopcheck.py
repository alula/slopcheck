import argparse
import glob
from pathlib import Path

from common import DIM, RESET, filter_scope, git_files, git_root, scope_for, scan_file


def has_glob(spec: str) -> bool:
    return any(ch in spec for ch in "*?[")


def expand_targets(specs: list[str], cwd: Path) -> list[Path]:
    targets: list[Path] = []
    for spec in specs:
        matches: list[Path]
        if has_glob(spec):
            matches = [Path(match).expanduser().resolve() for match in glob.glob(spec, recursive=True)]
            if not matches:
                raise SystemExit(f"slopcheck: no matches for {spec!r}")
        else:
            path = Path(spec).expanduser()
            if not path.exists():
                raise SystemExit(f"slopcheck: {spec!r} does not exist")
            matches = [path.resolve()]
        targets.extend(matches)

    deduped: list[Path] = []
    seen: set[Path] = set()
    for path in targets:
        if path not in seen:
            seen.add(path)
            deduped.append(path)
    return deduped


def collect_files_from_targets(targets: list[Path]) -> list[Path]:
    files: list[Path] = []
    for target in targets:
        if target.is_dir():
            files.extend(p for p in target.rglob("*") if p.is_file())
        elif target.is_file():
            files.append(target)
    return files


def within_repo(path: Path, repo: Path) -> bool:
    return path == repo or repo in path.parents


def filter_to_targets(files: list[Path], targets: list[Path]) -> list[Path]:
    return [path for path in files if any(path == target or target in path.parents for target in targets)]


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="slopcheck", description="Find suspicious non-ASCII punctuation in code."
    )
    parser.add_argument("target", nargs="*", help="Files, directories, or glob patterns to scan")
    parser.add_argument(
        "--git", action="store_true", help="Scan files from the git working tree"
    )
    parser.add_argument("--commit", help="Scan files from a specific commit")
    parser.add_argument(
        "--all-nonascii", action="store_true", help="Flag every non-ASCII character"
    )
    args = parser.parse_args()

    cwd = Path.cwd().resolve()
    targets = expand_targets(args.target or ["."], cwd)

    repo = None
    try:
        repo = git_root(cwd)
    except SystemExit:
        repo = None

    use_git = args.git or args.commit or (repo is not None and all(within_repo(target, repo) for target in targets))

    if use_git:
        repo = repo or git_root(cwd)
        files = git_files(repo, args.commit if args.git or args.commit else None)
        if not args.git and not args.commit:
            files = filter_scope(files, scope_for(cwd, repo), repo)
        files = filter_to_targets(files, targets)
        base = repo
    else:
        files = collect_files_from_targets(targets)
        base = cwd

    total = 0
    for file_path in files:
        total += scan_file(file_path, base, args.all_nonascii)

    if total:
        print(f"{DIM}{total} issue(s) found{RESET}")
        return 1

    print(
        "No unusual characters found, run with --help to see options for more aggressive checks."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
