import argparse
from pathlib import Path

from common import DIM, RESET, candidate_files, scan_file


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="slopcheck", description="Find suspicious non-ASCII punctuation in code."
    )
    parser.add_argument("target", nargs="?", default=".", help="Directory to scan")
    parser.add_argument(
        "--git", action="store_true", help="Scan files from the git working tree"
    )
    parser.add_argument("--commit", help="Scan files from a specific commit")
    parser.add_argument(
        "--all-nonascii", action="store_true", help="Flag every non-ASCII character"
    )
    args = parser.parse_args()

    root = Path(args.target).expanduser().resolve()
    base, files = candidate_files(root, args.git, args.commit)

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
