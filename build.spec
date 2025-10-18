from PyInstaller.utils.hooks import collect_data_files
block_cipher = None

a = Analysis(
    ['-m', 'app'],
    pathex=[],
    binaries=[],
    datas=collect_data_files('app', include_py_files=False),
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='ChessOverlayMVP',
    console=False,
    icon=None,
    upx=True,
)
