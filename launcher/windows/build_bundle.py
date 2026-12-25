"""Package a native Windows x64 launcher and the reviewed source it installs."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
from struct import unpack_from
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
ASSET_SUFFIXES = {".py", ".html", ".css", ".js", ".woff2", ".txt"}
DOCUMENTATION = (
    "docs/ARCHITECTURE.md",
    "docs/CONTRIBUTING.md",
    "docs/GRAPHICAL-SETUP.md",
    "docs/INDEX.md",
    "docs/MODEL-CATALOGUE.md",
    "docs/SECURITY.md",
    "docs/SUPPORT.md",
    "docs/WINDOWS-VALIDATION.md",
    "docs/WORKSPACE.md",
    "docs/design/PHASE-3.md",
    "docs/design/phase-3-screens.html",
    "docs/history/DESIGN-STUDY-01.html",
    "docs/release/READINESS.md",
    "docs/release/WINDOWS-CHECKLIST.md",
    "docs/release/WINDOWS-RESULTS.md",
    "docs/validation/BENCHMARK-VARIABILITY.md",
    "docs/validation/PHASE-4-VALIDATION.md",
    "docs/validation/V1-VALIDATION.md",
    "docs/validation/WORKSPACE-VALIDATION.md",
)


def verify_bundle(output: Path, source_names: set[str]) -> None:
    with ZipFile(output) as bundle:
        names = bundle.namelist()
        if len(set(names)) != len(names) or set(names) != source_names | {"SOURCE_ID", "Launch LocalInferenceLab.exe"}:
            raise ValueError("Bundle inventory does not match the application files.")
        if bundle.testzip() is not None:
            raise ValueError("Bundle contains a damaged file.")
        executable = bundle.read("Launch LocalInferenceLab.exe")
        pe = unpack_from("<I", executable, 0x3C)[0]
        if (executable[pe:pe + 4] != b"PE\0\0" or unpack_from("<H", executable, pe + 4)[0] != 0x8664
                or unpack_from("<H", executable, pe + 24 + 68)[0] != 2):
            raise ValueError("Expected a Windows x64 graphical executable.")


def build(output: Path, go: str):
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    files = [
        ROOT / name for name in (
            "pyproject.toml", "README.md", "LICENSE", "launcher/windows/bootstrap.py",
            "launcher/windows/START-HERE.txt", *DOCUMENTATION,
        )
    ]
    files += [path for path in (ROOT / "src").rglob("*") if path.is_file() and path.suffix in ASSET_SUFFIXES
              and not path.is_symlink() and "__pycache__" not in path.parts and ".egg-info" not in str(path)]
    fingerprint = sha256()
    with TemporaryDirectory(dir=output.parent) as temporary:
        launcher = Path(temporary) / "Launch LocalInferenceLab.exe"
        env = {**os.environ, "GOOS": "windows", "GOARCH": "amd64", "CGO_ENABLED": "0", "GOTELEMETRY": "off"}
        subprocess.run([go, "build", "-trimpath", "-ldflags=-s -w -H windowsgui",
                        "-o", str(launcher), str(ROOT / "launcher/windows/main_windows.go")],
                       env=env, cwd=ROOT, check=True)
        with ZipFile(output, "w", compression=ZIP_DEFLATED) as bundle:
            bundle.write(launcher, launcher.name)
            for file in sorted(files):
                name = file.relative_to(ROOT).as_posix()
                data = file.read_bytes()
                fingerprint.update(name.encode() + b"\0" + data + b"\0")
                bundle.writestr(name, data)
            bundle.writestr("SOURCE_ID", fingerprint.hexdigest() + "\n")
    verify_bundle(output, {file.relative_to(ROOT).as_posix() for file in files})
    print(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--go", default="go")
    args = parser.parse_args()
    build(args.output, args.go)
