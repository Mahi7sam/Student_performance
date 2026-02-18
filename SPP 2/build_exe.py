import PyInstaller.__main__
import os
import sys

# Define specific paths
base_dir = os.path.dirname(os.path.abspath(__file__))
icon_path = os.path.join(base_dir, "images", "logo.ico")

# Verify critical assets
if not os.path.exists(icon_path):
    print(f"Warning: Icon file not found at {icon_path}")

# PyInstaller arguments
# Note: On Windows, use ';' for add-data separator.
args = [
    'GUI.py',                            # Script to bundle
    '--name=StudentPerformanceDetails',  # Name of the executable
    '--onefile',                         # Create a single executable file
    '--windowed',                        # No console window
    f'--icon={icon_path}',               # Icon file
    '--add-data=images;images',          # Bundle images folder
    '--add-data=models;models',          # Bundle models folder
    '--clean',                           # Clean cache
    '--noconfirm',                       # Do not ask for confirmation
    
    # Hidden imports often needed for sklearn/pandas in onefile mode
    '--hidden-import=sklearn',
    '--hidden-import=sklearn.utils._cython_blas',
    '--hidden-import=sklearn.neighbors.typedefs',
    '--hidden-import=sklearn.neighbors.quad_tree',
    '--hidden-import=sklearn.tree',
    '--hidden-import=sklearn.tree._utils',
    '--hidden-import=sklearn.ensemble',
    '--hidden-import=pandas',
    '--hidden-import=numpy',
    '--hidden-import=PIL',
    '--hidden-import=PIL._tkinter_finder',
]

print("Starting Build Process...")
print(f"Arguments: {args}")

try:
    PyInstaller.__main__.run(args)
    print("\nBuild completed successfully!")
    print(f"Executable should be in: {os.path.join(base_dir, 'dist', 'StudentPerformanceDetails.exe')}")
except Exception as e:
    print(f"\nBuild failed: {e}")
