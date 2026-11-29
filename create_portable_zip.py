import os
import zipfile
from pathlib import Path

# Derived from this file's location — previously hardcoded to C:/VidBrief,
# which made the "portable" package buildable only on one machine.
ROOT_DIR = Path(__file__).resolve().parent
OUTPUT_ZIP = ROOT_DIR / "vidbrief-portable.zip"

EXCLUDE_DIRS = {
    ".venv",
    "node_modules",
    ".git",
    "dist",
    ".vite-cache",
    ".tsbuildinfo",
    "__pycache__",
    ".pytest_cache",
    ".pytest-tmp",
}

EXCLUDE_FILES = {
    ".env",
    "vidbrief-portable.zip",
    "vidbrief.db",
}

def should_exclude(rel_path: Path) -> bool:
    parts = rel_path.parts
    for p in parts:
        if p in EXCLUDE_DIRS or p.startswith(".venv"):
            return True
        if p.startswith("vidbrief-tmp-"):
            return True
    
    if rel_path.name in EXCLUDE_FILES:
        return True
    
    if rel_path.suffix in (".pyc", ".pyo", ".log"):
        return True
    
    # Don't include uploaded or generated media in storage, only .gitkeep
    if len(parts) >= 2 and parts[0] == "storage":
        if parts[1] in ("uploads", "outputs", "temp") and len(parts) > 2:
            if rel_path.name != ".gitkeep":
                return True
                
    return False

def make_portable_zip():
    print(f"Creating portable zip: {OUTPUT_ZIP} ...")
    count = 0
    with zipfile.ZipFile(OUTPUT_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(ROOT_DIR):
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and not d.startswith("vidbrief-tmp-")]
            for file in files:
                file_path = Path(root) / file
                rel_path = file_path.relative_to(ROOT_DIR)
                
                if should_exclude(rel_path):
                    continue
                
                zf.write(file_path, arcname=str(rel_path))
                count += 1
                
    size_mb = os.path.getsize(OUTPUT_ZIP) / (1024 * 1024)
    print(f"Successfully packaged {count} files into {OUTPUT_ZIP} ({size_mb:.2f} MB)")

if __name__ == "__main__":
    make_portable_zip()
