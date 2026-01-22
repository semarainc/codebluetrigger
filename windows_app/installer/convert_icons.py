"""
Icon Converter Script
Converts PNG icons to ICO format for Windows executable packaging.
Requires Pillow (pip install pillow)
"""
import os
import sys

def convert_png_to_ico(png_path, ico_path):
    try:
        from PIL import Image
    except ImportError:
        print("Error: Pillow is not installed. Icons cannot be converted.")
        print("Run: pip install pillow")
        return False

    if not os.path.exists(png_path):
        print(f"Warning: Source icon not found: {png_path}")
        return False
        
    try:
        img = Image.open(png_path)
        img.save(ico_path, format='ICO', sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
        print(f"Converted: {os.path.basename(png_path)} -> {os.path.basename(ico_path)}")
        return True
    except Exception as e:
        print(f"Error converting {png_path}: {e}")
        return False

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    assets_dir = os.path.join(script_dir, "assets")
    
    # Icons to convert
    conversions = [
        ("installer_icon.png", "installer_icon.ico"),
        ("uninstaller_icon.png", "uninstaller_icon.ico"),
        # Also convert main app icon if present in main assets
        (os.path.join("..", "..", "assets", "icon.png"), os.path.join("..", "..", "assets", "icon.ico"))
    ]
    
    print("Converting icons...")
    for src, dst in conversions:
        # Resolve full paths
        if not os.path.isabs(src):
            src_path = os.path.join(assets_dir, src)
        else:
            src_path = src
            
        if not os.path.isabs(dst):
            dst_path = os.path.join(assets_dir, dst)
        else:
            dst_path = dst
            
        convert_png_to_ico(src_path, dst_path)

if __name__ == "__main__":
    main()
