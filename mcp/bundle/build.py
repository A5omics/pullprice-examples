"""Build outside the checkout from the locked JavaScript dependency graph."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

here = Path(__file__).resolve().parent
source = here.parent
manifest = json.loads((here / "manifest.json").read_text())
version = manifest["version"]
artifact = "pullprice-" + version + ".mcpb"
if len(sys.argv) != 2:
    raise SystemExit("Usage: python3 build.py OUTPUT_DIRECTORY")
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
dest = out / artifact
if dest.exists():
    raise SystemExit("Select a fresh output directory")
with tempfile.TemporaryDirectory() as work:
    stage = Path(work)
    for name in ("pullprice-mcp.mjs", "package.json", "package-lock.json"):
        shutil.copyfile(source / name, stage / name)
    shutil.copyfile(here / "manifest.json", stage / "manifest.json")
    subprocess.run(["npm", "ci", "--ignore-scripts", "--omit=dev", "--no-fund", "--no-audit"], cwd=stage, check=True)
    subprocess.run(["npm", "audit", "--omit=dev", "--audit-level=high"], cwd=stage, check=True)
    with zipfile.ZipFile(dest, "x") as archive:
        for path in sorted(stage.rglob("*")):
            relative = path.relative_to(stage)
            if ".bin" in relative.parts or path.name == ".package-lock.json":
                continue
            if path.is_symlink():
                raise ValueError(relative)
            if not path.is_file():
                continue
            if path.name in (".env", ".npmrc", ".DS_Store"):
                raise ValueError(relative)
            info = zipfile.ZipInfo(relative.as_posix(), (2026, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
digest = hashlib.sha256(dest.read_bytes()).hexdigest()
print(digest, artifact)
metadata = here / "server.json"
if metadata.exists():
    detail = json.loads(metadata.read_text())
    package = detail["packages"][0]
    if detail["version"] != version or not package["identifier"].endswith("/" + artifact) or package["fileSha256"] != digest:
        raise SystemExit("Bundle does not match server.json")
