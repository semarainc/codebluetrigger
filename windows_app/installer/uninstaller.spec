# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Code Blue Announcer Uninstaller
Builds a single-file uninstaller with UAC elevation
"""

import os

block_cipher = None

INSTALLER_DIR = os.path.dirname(os.path.abspath(SPEC))

a = Analysis(
    ['uninstaller.py'],
    pathex=[INSTALLER_DIR],
    binaries=[],
    datas=[],
    hiddenimports=[
        'PyQt5',
        'PyQt5.QtCore',
        'PyQt5.QtWidgets',
        'PyQt5.QtGui',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'tcl', '_tkinter', 'tk'],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='uninstaller',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Windowed mode
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(INSTALLER_DIR, 'assets', 'uninstaller_icon.ico') if os.path.exists(os.path.join(INSTALLER_DIR, 'assets', 'uninstaller_icon.ico')) else None,
    uac_admin=True,  # Request administrator privileges
    uac_uiaccess=False,
)
