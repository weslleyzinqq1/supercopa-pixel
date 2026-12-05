# -*- mode: python ; coding: utf-8 -*-


from PyInstaller.utils.hooks import collect_all
pil_datas, pil_binaries, pil_hiddenimports = collect_all("PIL")

a = Analysis(
    ['supercopa_pixel.py'],
    pathex=[],
    binaries=pil_binaries,
    datas=[('assets', 'assets'), ('cloud_config.json', '.')] + pil_datas,
    hiddenimports=['discord_presence', 'pypresence', 'auto_updater', 'urllib3', 'urllib3.connectionpool', 'urllib3.util', 'PIL', 'PIL.Image', 'PIL.ImageDraw', 'PIL.ImageTk', 'PIL.ImageOps'] + pil_hiddenimports,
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
