"""
Build script for Code Blue Windows Installer
Run this on Windows to build the complete installer package

Usage:
    python build_installer.py
"""

import os
import sys
import shutil
import zipfile
import subprocess

# Paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PARENT_DIR = os.path.dirname(SCRIPT_DIR)
DIST_DIR = os.path.join(SCRIPT_DIR, "dist")
BUILD_DIR = os.path.join(SCRIPT_DIR, "build")
ASSETS_DIR = os.path.join(SCRIPT_DIR, "assets")

def run_command(cmd, cwd=None):
    """Run a command and check for errors"""
    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, cwd=cwd)
    if result.returncode != 0:
        print(f"Error: Command failed with code {result.returncode}")
        sys.exit(1)

def clean_build():
    """Clean previous build artifacts"""
    print("Cleaning previous build...")
    for d in [DIST_DIR, BUILD_DIR]:
        if os.path.exists(d):
            shutil.rmtree(d)
    os.makedirs(DIST_DIR, exist_ok=True)
    os.makedirs(ASSETS_DIR, exist_ok=True)

def build_main_app():
    """Build the main application"""
    print("\n=== Building Main Application ===")
    spec_file = os.path.join(PARENT_DIR, "CodeBlueAnnouncer.spec")
    if os.path.exists(spec_file):
        run_command(["pyinstaller", "--clean", spec_file], cwd=PARENT_DIR)
    else:
        # Build without spec file
        main_py = os.path.join(PARENT_DIR, "main.py")
        run_command([
            "pyinstaller",
            "--onefile",
            "--windowed",
            "--name", "CodeBlueAnnouncer",
            "--add-data", f"{os.path.join(PARENT_DIR, 'assets')};assets",
            "--add-data", f"{os.path.join(os.path.dirname(PARENT_DIR), 'shared')};shared",
            main_py
        ], cwd=PARENT_DIR)
        
    # Copy config file to dist so it gets included in the zip
    config_src = os.path.join(PARENT_DIR, "codeblue_config.json")
    config_dst = os.path.join(PARENT_DIR, "dist", "codeblue_config.json")
    if os.path.exists(config_src):
        shutil.copy2(config_src, config_dst)
        print(f"Copied config: {config_src} -> {config_dst}")
    else:
        print(f"Warning: Config file not found at {config_src}")

def create_app_zip():
    """Create zip of the built application"""
    print("\n=== Creating App Package ===")
    
    # Source: dist folder from main app build
    app_dist = os.path.join(PARENT_DIR, "dist")
    app_zip_path = os.path.join(ASSETS_DIR, "app.cfz")
    
    if not os.path.exists(app_dist):
        print("Error: Main app not built. Run build_main_app first.")
        return False
    
    # Create zip
    with zipfile.ZipFile(app_zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(app_dist):
            for file in files:
                file_path = os.path.join(root, file)
                arcname = os.path.relpath(file_path, app_dist)
                zf.write(file_path, arcname)
    
    print(f"Created: {app_zip_path}")
    return True

def build_uninstaller():
    """Build the uninstaller"""
    print("\n=== Building Uninstaller ===")
    spec_file = os.path.join(SCRIPT_DIR, "uninstaller.spec")
    run_command(["pyinstaller", "--clean", spec_file], cwd=SCRIPT_DIR)
    
    # Copy to assets for embedding
    uninstaller_exe = os.path.join(DIST_DIR, "uninstaller.exe")
    if os.path.exists(uninstaller_exe):
        shutil.copy(uninstaller_exe, ASSETS_DIR)
        print(f"Copied uninstaller.exe to assets")

def build_installer():
    """Build the final installer"""
    print("\n=== Building Installer ===")
    spec_file = os.path.join(SCRIPT_DIR, "installer.spec")
    run_command(["pyinstaller", "--clean", spec_file], cwd=SCRIPT_DIR)
    
    # Check output
    installer_exe = os.path.join(DIST_DIR, "CodeBlueInstaller.exe")
    if os.path.exists(installer_exe):
        print(f"\n✓ Installer built successfully!")
        print(f"  Output: {installer_exe}")
        return True
    else:
        print("Error: Installer not found in dist folder")
        return False

def main():
    print("=" * 50)
    print(" Code Blue Installer Build Script")
    print("=" * 50)
    
    # Check if running on Windows
    if sys.platform != 'win32':
        print("Warning: This script is intended for Windows.")
        print("Some features may not work on other platforms.")
    
    # Check for PyInstaller
    try:
        import PyInstaller
        print(f"PyInstaller version: {PyInstaller.__version__}")
    except ImportError:
        print("Error: PyInstaller not installed. Run: pip install pyinstaller")
        sys.exit(1)
    
    # Build steps
    clean_build()
    
    # Step 0: Convert icons
    print("\n=== Converting Icons ===")
    convert_script = os.path.join(SCRIPT_DIR, "convert_icons.py")
    if os.path.exists(convert_script):
        run_command(["python", convert_script], cwd=SCRIPT_DIR)
    
    # Step 1: Build main app
    build_main_app()
    
    # Step 2: Create app.cfz
    if not create_app_zip():
        sys.exit(1)
    
    # Step 3: Build uninstaller
    build_uninstaller()
    
    # Step 4: Build installer
    if build_installer():
        print("\n" + "=" * 50)
        print(" BUILD COMPLETE!")
        print("=" * 50)
        print(f"\nOutput files in: {DIST_DIR}")
        print("- CodeBlueInstaller.exe (distributable installer)")
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
