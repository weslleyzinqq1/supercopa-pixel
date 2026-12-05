# -*- mode: python ; coding: utf-8 -*-


a = Analysis(
    ['supercopa_pixel.py'],
    pathex=[],
    binaries=[],
    datas=[('assets', 'assets'), ('cloud_config.json', '.')],
    hiddenimports=['discord_presence', 'pypresence', 'auto_updater', 'urllib3', 'urllib3.connectionpool', 'urllib3.util'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='SupercopaPixel',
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
    icon=['supercopapixel.ico'],
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SupercopaPixel',
)
