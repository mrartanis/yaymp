from __future__ import annotations

import argparse
import shutil
import subprocess
from collections import deque
from pathlib import Path


def _run(command: list[str]) -> str:
    return subprocess.check_output(command, text=True)


def _run_quiet(command: list[str]) -> None:
    subprocess.run(command, check=True)


def _resolve_dependency(source: Path, name: str) -> Path:
    if name.startswith("@loader_path/"):
        return source.parent / name.removeprefix("@loader_path/")
    if not name.startswith("@rpath/"):
        return Path(name)

    # Homebrew libraries can locate siblings relative to the original dylib.
    # Resolve their run paths before flattening the tree into the app bundle.
    for line in _run(["otool", "-l", str(source)]).splitlines():
        if not line.strip().startswith("path "):
            continue
        rpath = line.strip().removeprefix("path ").rsplit(" (offset ", 1)[0]
        directory = Path(rpath.replace("@loader_path", str(source.parent)))
        candidate = directory / name.removeprefix("@rpath/")
        if directory.is_absolute() and candidate.is_file():
            return candidate
    raise FileNotFoundError(f"Unable to resolve {name} referenced by {source}")


def _linked_libraries(path: Path) -> list[str]:
    # The first two lines are the filename and the dylib's own install name.
    lines = _run(["otool", "-L", str(path)]).splitlines()[2:]
    libraries: list[str] = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        library = stripped.rsplit(" (compatibility version ", 1)[0]
        if not library.startswith(("/System/Library/", "/usr/lib/", "@executable_path/")):
            libraries.append(library)
    return libraries


def _copy_library(source: Path, target_dir: Path, target_name: str | None = None) -> Path:
    target = target_dir / (target_name or source.name)
    if target.exists():
        return target
    shutil.copy2(source, target)
    target.chmod(0o644)
    subprocess.run(["xattr", "-c", str(target)], check=False)
    return target


def bundle_dylibs(root_library: Path, target_dir: Path) -> None:
    """Copy the libmpv dependency tree and make its links relative to the bundle."""
    target_dir.mkdir(parents=True, exist_ok=True)
    pending = deque([(root_library.resolve(), root_library.name)])
    visited: set[Path] = set()

    while pending:
        source, name = pending.popleft()
        library = _copy_library(source, target_dir, target_name=name)
        if library in visited:
            continue
        visited.add(library)

        command = ["install_name_tool", "-id", f"@loader_path/{name}"]
        for dependency in _linked_libraries(source):
            dependency_path = _resolve_dependency(source, dependency).resolve(strict=True)
            dependency_name = Path(dependency).name
            pending.append((dependency_path, dependency_name))
            command.extend(["-change", dependency, f"@loader_path/{dependency_name}"])
        _run_quiet([*command, str(library)])


def main() -> int:
    parser = argparse.ArgumentParser(description="Bundle macOS dylib dependencies.")
    parser.add_argument("--root-library", required=True, type=Path)
    parser.add_argument("--target-dir", required=True, type=Path)
    args = parser.parse_args()

    bundle_dylibs(root_library=args.root_library, target_dir=args.target_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
