import argparse
import shutil
import tempfile
import zipapp
from pathlib import Path


COMMANDS = ["slopcheck"]


def build_one(command: str, source_dir: Path, out_dir: Path) -> Path:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        shutil.copy2(source_dir / "common.py", tmp_path / "common.py")
        shutil.copy2(source_dir / f"{command}.py", tmp_path / f"{command}.py")
        (tmp_path / "__main__.py").write_text(
            f"from {command} import main\nraise SystemExit(main())\n", encoding="utf-8"
        )
        target = out_dir / command
        zipapp.create_archive(
            tmp_path, target=target, interpreter="/usr/bin/env python3"
        )
        target.chmod(0o755)
        return target


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build self-contained slopcheck/slopfix executables."
    )
    parser.add_argument("--out", default="dist", help="Output directory")
    args = parser.parse_args()

    source_dir = Path(__file__).resolve().parent
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    for command in COMMANDS:
        build_one(command, source_dir, out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
