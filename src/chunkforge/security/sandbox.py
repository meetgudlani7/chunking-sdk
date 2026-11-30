import json
import os
import shutil
import sys
from pathlib import Path

from chunkforge.config.schema import Config
from chunkforge.core.errors import BackendUnavailable


def sandbox_command(command: list[str], scratch: Path, config: Config) -> list[str]:
    import chunkforge

    package = Path(chunkforge.__file__).parent.resolve()
    reads = {
        str(Path(sys.prefix).absolute()),
        str(Path(sys.prefix).resolve()),
        str(Path(sys.base_prefix).absolute()),
        str(Path(sys.base_prefix).resolve()),
        str(package),
        str(scratch.resolve()),
        "/usr",
        "/bin",
        "/sbin",
        "/lib",
        "/lib64",
        "/System",
        "/Library/Apple",
        "/Applications/LibreOffice.app",
        "/opt/homebrew",
        "/private/etc",
        "/etc/ld.so.cache",
        "/etc/fonts",
        "/etc/libreoffice",
        "/etc/locale.alias",
        "/dev",
    }
    # uv-managed environments can point through an additional interpreter symlink.
    # Bind each target directory at its original path so that exec can resolve it.
    executable = Path(sys.executable).absolute()
    seen: set[Path] = set()
    while executable.is_symlink() and executable not in seen:
        seen.add(executable)
        target = executable.readlink()
        executable = target if target.is_absolute() else executable.parent / target
        reads.add(str(executable.parent.parent))
    for asset in (
        config.intelligence.embeddings.model_dir,
        config.chunking.tokenizer_path,
        config.parser.whisper_model,
    ):
        if asset:
            path = Path(asset).resolve()
            reads.add(str(path if path.is_dir() else path.parent))
    if sys.platform == "darwin":
        if not shutil.which("sandbox-exec"):
            raise BackendUnavailable("native sandbox-exec is unavailable")
        parents = {str(parent) for path in reads for parent in Path(path).parents}
        subpaths = " ".join(f"(subpath {json.dumps(path)})" for path in sorted(reads))
        subpaths += " " + " ".join(f"(literal {json.dumps(path)})" for path in sorted(parents))
        writable = f'(subpath {json.dumps(str(scratch.resolve()))}) (literal "/dev/null")'
        profile = (
            "(version 1)(allow default)(deny network*)"
            f"(deny file-read-data (require-not (require-any {subpaths})))"
            f"(deny file-write* (require-not (require-any {writable})))"
        )
        return ["sandbox-exec", "-p", profile, *command]
    if sys.platform.startswith("linux"):
        binary = shutil.which("bwrap")
        if binary is None:
            raise BackendUnavailable(
                "sandbox mode requires bubblewrap; install it or use a restricted container"
            )
        wrapped = [
            binary,
            "--die-with-parent",
            "--new-session",
            "--unshare-net",
            "--unshare-pid",
            "--proc",
            "/proc",
            "--dev",
            "/dev",
            "--tmpfs",
            "/tmp",
        ]
        for read_path in sorted(reads):
            if Path(read_path).exists() and read_path not in {str(scratch.resolve()), "/dev"}:
                wrapped.extend(["--ro-bind", read_path, read_path])
        # Native libraries need getpwuid/getgrgid without exposing host account files.
        passwd, group = scratch / "sandbox.passwd", scratch / "sandbox.group"
        passwd.write_text(f"worker:x:{os.getuid()}:{os.getgid()}:Worker:{scratch}:/bin/false\n")
        group.write_text(f"worker:x:{os.getgid()}:\n")
        wrapped.extend(
            [
                "--bind",
                str(scratch.resolve()),
                str(scratch.resolve()),
                "--ro-bind",
                str(passwd),
                "/etc/passwd",
                "--ro-bind",
                str(group),
                "/etc/group",
                "--chdir",
                str(scratch),
            ]
        )
        return [*wrapped, "--", *command]
    raise BackendUnavailable("native sandbox is unavailable on this platform")
