"""Local, deterministic extraction of project files into an agent-readable Markdown file."""

from __future__ import annotations

import ast
import os
import re
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath


OUTPUT_NAME = "MemoriaOptimizada.md"
EXCLUDED_DIRECTORIES = {
    ".git",
    "venv",
    ".venv",
    "node_modules",
    "__pycache__",
}
BINARY_EXTENSIONS = {
    ".7z",
    ".a",
    ".avi",
    ".bmp",
    ".class",
    ".dll",
    ".doc",
    ".docx",
    ".eot",
    ".exe",
    ".gif",
    ".gz",
    ".ico",
    ".jar",
    ".jpeg",
    ".jpg",
    ".lib",
    ".mp3",
    ".mp4",
    ".o",
    ".odt",
    ".pdf",
    ".png",
    ".ppt",
    ".pptx",
    ".pyc",
    ".so",
    ".sqlite",
    ".tar",
    ".ttf",
    ".wav",
    ".webp",
    ".woff",
    ".woff2",
    ".xls",
    ".xlsx",
    ".zip",
}
LANGUAGES = {
    ".c": "c",
    ".cc": "cpp",
    ".cpp": "cpp",
    ".cs": "csharp",
    ".css": "css",
    ".go": "go",
    ".h": "c",
    ".hpp": "cpp",
    ".java": "java",
    ".js": "javascript",
    ".jsx": "jsx",
    ".kt": "kotlin",
    ".php": "php",
    ".py": "python",
    ".rb": "ruby",
    ".rs": "rust",
    ".sh": "bash",
    ".sql": "sql",
    ".swift": "swift",
    ".ts": "typescript",
    ".tsx": "tsx",
}

_REFERENCE_PATTERN = re.compile(
    r"^\s*(?:"
    r"import\s+.+|"
    r"from\s+.+\s+import\s+.+|"
    r"#\s*include\s*[<\"].+[>\"]|"
    r"(?:export\s+)?import\s+.+|"
    r"(?:const|let|var)\s+.+\s*=\s*require\(.+\)|"
    r"using\s+[\w.]+;"
    r")\s*$"
)
_SYMBOL_PATTERN = re.compile(
    r"^\s*(?:export\s+)?(?:"
    r"(?:async\s+)?function\b|class\b|interface\b|type\b|enum\b|"
    r"def\b|struct\b|trait\b|fn\b|func\b|"
    r"public\s+(?:static\s+)?(?:class|interface|enum|void|[\w<>.?]+)\b"
    r").*"
)


@dataclass(frozen=True)
class FileRecord:
    path: str
    content: str | None
    line_count: int
    references: tuple[str, ...] = ()
    symbols: tuple[str, ...] = ()
    error: str | None = None


@dataclass(frozen=True)
class ScanResult:
    source: Path
    generated_at: str
    records: tuple[FileRecord, ...]
    walk_errors: tuple[str, ...] = ()


def desktop_directory() -> Path:
    """Return the user's actual Desktop folder, including redirected Windows folders."""
    if os.name == "nt":
        import ctypes

        buffer = ctypes.create_unicode_buffer(32768)
        result = ctypes.windll.shell32.SHGetFolderPathW(
            None, 0x0010, None, 0, buffer
        )
        if result != 0:
            raise OSError(f"No se pudo localizar el Escritorio de Windows (código {result}).")
        return Path(buffer.value)
    return Path.home() / "Desktop"


def _is_binary(data: bytes) -> bool:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return False
    sample = data[:8192]
    if b"\x00" in sample:
        return True
    if not sample:
        return False
    non_text = sum(
        byte < 32 and byte not in (7, 8, 9, 10, 12, 13, 27) for byte in sample
    )
    return non_text / len(sample) > 0.03


def _decode_text(data: bytes) -> str:
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252")


def _extract_python(content: str) -> tuple[list[str], list[str]]:
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return [], []

    references: list[tuple[int, str]] = []
    symbols: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            references.append((node.lineno, content.splitlines()[node.lineno - 1].strip()))
        elif isinstance(node, ast.ImportFrom):
            references.append((node.lineno, content.splitlines()[node.lineno - 1].strip()))
        elif isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            symbols.append((node.lineno, content.splitlines()[node.lineno - 1].strip()))
    return (
        [line for _, line in sorted(references)],
        [line for _, line in sorted(symbols)],
    )


def _extract_structure(path: str, content: str) -> tuple[tuple[str, ...], tuple[str, ...], tuple[str, ...]]:
    lines = content.splitlines()
    headings = tuple(
        line.strip()
        for line in lines
        if re.match(r"^\s{0,3}#{1,6}\s+\S", line)
    )
    extension = Path(path).suffix.lower()
    if extension == ".py":
        references, symbols = _extract_python(content)
    else:
        references = [line.strip() for line in lines if _REFERENCE_PATTERN.match(line)]
        symbols = [line.strip() for line in lines if _SYMBOL_PATTERN.match(line)]
    return headings, tuple(references), tuple(symbols)


def _read_record(path: Path, relative_path: str) -> FileRecord | None:
    if path.suffix.lower() in BINARY_EXTENSIONS:
        return None
    try:
        data = path.read_bytes()
    except OSError as exc:
        return FileRecord(relative_path, None, 0, error=str(exc))
    if _is_binary(data):
        return None
    try:
        content = _decode_text(data)
    except UnicodeDecodeError as exc:
        return FileRecord(relative_path, None, 0, error=f"No se pudo decodificar como texto: {exc}")

    content = content.replace("\r\n", "\n").replace("\r", "\n")
    headings, references, symbols = _extract_structure(relative_path, content)
    return FileRecord(
        path=relative_path,
        content=content,
        line_count=len(content.splitlines()),
        references=references,
        symbols=symbols,
    )


def scan_path(source_path: str | Path, output_path: str | Path | None = None) -> ScanResult:
    source = Path(source_path).expanduser().resolve(strict=True)
    if not source.is_file() and not source.is_dir():
        raise ValueError(f"La ruta no es un archivo ni una carpeta: {source}")

    output_resolved = Path(output_path).expanduser().resolve() if output_path else None
    records: list[FileRecord] = []
    walk_errors: list[str] = []

    def add_file(file_path: Path, relative_path: str) -> None:
        if output_resolved and file_path.resolve() == output_resolved:
            return
        record = _read_record(file_path, relative_path)
        if record is not None:
            records.append(record)

    if source.is_file():
        add_file(source, source.name)
    else:
        def on_walk_error(exc: OSError) -> None:
            walk_errors.append(str(exc))

        for current, directories, filenames in os.walk(
            source, topdown=True, onerror=on_walk_error, followlinks=False
        ):
            directories[:] = sorted(
                name
                for name in directories
                if not name.startswith(".") and name.lower() not in EXCLUDED_DIRECTORIES
            )
            for filename in sorted(filenames):
                file_path = Path(current) / filename
                relative_path = file_path.relative_to(source).as_posix()
                add_file(file_path, relative_path)

    records.sort(key=lambda record: record.path.casefold())
    return ScanResult(
        source=source,
        generated_at=datetime.now().astimezone().isoformat(timespec="seconds"),
        records=tuple(records),
        walk_errors=tuple(walk_errors),
    )


def _tree_lines(records: tuple[FileRecord, ...]) -> list[str]:
    tree: dict[str, dict] = {}
    for record in records:
        node = tree
        parts = PurePosixPath(record.path).parts
        for part in parts:
            node = node.setdefault(part, {})

    result: list[str] = []

    def visit(node: dict[str, dict], depth: int) -> None:
        for name in sorted(node, key=str.casefold):
            result.append(f'{"  " * depth}- `{name}`')
            visit(node[name], depth + 1)

    visit(tree, 0)
    return result


def render_markdown(result: ScanResult) -> str:
    lines = [
        "# Memoria optimizada del proyecto",
        "",
        f"- Fecha de generación: {result.generated_at}",
        f"- Ruta de origen: `{result.source}`",
        "- Método: extracción local y determinista; el contenido textual original se conserva.",
        "",
        "## Índice de archivos",
        "",
    ]
    tree = _tree_lines(result.records)
    lines.extend(tree or ["- No se encontraron archivos de texto."])
    lines.extend(["", "## Contenido y estructura", ""])

    for record in result.records:
        lines.extend([f"### `{record.path}`", ""])
        if record.error:
            lines.extend([f"- Estado: no se pudo leer ({record.error})", ""])
            continue

        lines.append(f"- Líneas: {record.line_count}")
        headings, _, _ = _extract_structure(record.path, record.content or "")
        if headings:
            lines.extend(["- Encabezados detectados:"])
            lines.extend(f"  - {heading}" for heading in headings)
        if record.symbols:
            lines.extend(["- Símbolos detectados:"])
            lines.extend(f"  - `{symbol}`" for symbol in record.symbols)
        if record.references:
            lines.extend(["- Importaciones o referencias explícitas detectadas:"])
            lines.extend(f"  - `{reference}`" for reference in record.references)

        language = LANGUAGES.get(Path(record.path).suffix.lower(), "")
        fence = "```"
        while fence in (record.content or ""):
            fence += "`"
        lines.extend(
            [
                "",
                f"{fence}{language}",
                record.content or "",
                fence,
                "",
            ]
        )

    if result.walk_errors:
        lines.extend(["## Errores al recorrer carpetas", ""])
        lines.extend(f"- {error}" for error in result.walk_errors)
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def write_memory(
    source_path: str | Path, output_path: str | Path
) -> ScanResult:
    output = Path(output_path).expanduser()
    result = scan_path(source_path, output)
    output.parent.mkdir(parents=True, exist_ok=True)
    content = render_markdown(result)

    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=output.parent,
            prefix=f".{OUTPUT_NAME}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(content)
        os.replace(temporary_path, output)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return result
