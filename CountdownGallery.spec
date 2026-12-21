# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['CountdownGallery.py'],
    pathex=[],
    binaries=[],
    datas=[('config.ui', '.')],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

# Exclude PyQt5's older VC++ runtime DLLs to prevent runtime collisions
a.binaries = [
    x for x in a.binaries
    if not x[0].lower().endswith((
        'pyqt5\\qt5\\bin\\msvcp140.dll',
        'pyqt5\\qt5\\bin\\vcruntime140.dll',
        'pyqt5\\qt5\\bin\\vcruntime140_1.dll',
    ))
]

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='CountdownGallery',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
