# -*- mode: python ; coding: utf-8 -*-

import os
from PyInstaller.utils.hooks import collect_all, collect_submodules

block_cipher = None

datas = [
    ("templates", "templates"),
    ("database/schema.sql", "database"),
    ("models/vosk-model-small-en-us-0.15", "models/vosk-model-small-en-us-0.15"),
    ("models/speechbrain", "models/speechbrain"),
    ("ml/model", "ml/model"),
]

# Include static/ excluding user-uploaded files in static/uploads/
for root, dirs, files in os.walk("static"):
    rel_root = os.path.relpath(root, ".")
    if rel_root.startswith(os.path.join("static", "uploads")):
        continue
    for fname in files:
        src = os.path.join(root, fname)
        datas.append((src, rel_root))

if os.path.exists(".env"):
    datas.append((".env", "."))
elif os.path.exists(".env.example"):
    datas.append((".env.example", "."))

binaries = []
hiddenimports = [
    "waitress",
    "webview",
    "pythonnet",
    "clr_loader",
    "scipy",
    "sklearn",
    "joblib",
    "torchaudio",
    "reportlab",
    "google.generativeai",
    "ml",
    "ml.config",
    "ml.predict",
    "ml.preprocess",
    "backend",
]

hiddenimports += [m for m in collect_submodules("backend") if ".tests" not in m]
hiddenimports += [m for m in collect_submodules("scipy") if ".tests" not in m]
hiddenimports += [m for m in collect_submodules("sklearn") if ".tests" not in m]
hiddenimports += [m for m in collect_submodules("reportlab") if ".tests" not in m]

for pkg in ("speechbrain", "vosk", "librosa", "soundfile", "imageio_ffmpeg", "webview"):
    pkg_datas, pkg_binaries, pkg_hidden = collect_all(pkg)
    datas += pkg_datas
    binaries += pkg_binaries
    hiddenimports += pkg_hidden

a = Analysis(
    ["desktop_launcher.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=list(set(hiddenimports)),
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "node_modules",
        ".venv",
        ".git",
        "logs",
        "uploads",
        "backups",
        "voice",
        "voice_embeddings",
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="SmartClassroom",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name="SmartClassroom",
)
