from pathlib import Path

from ..state import CodeFile


def load_files(paths: list[str]) -> list[CodeFile]:
    files: list[CodeFile] = []
    for raw_path in paths:
        path = Path(raw_path)
        if not path.is_file():
            raise FileNotFoundError(f"Not a file: {raw_path}")
        files.append(CodeFile(path=str(path), content=path.read_text(encoding="utf-8")))
    return files
