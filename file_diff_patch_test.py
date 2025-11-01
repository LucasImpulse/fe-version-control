"""
This file is just for testing the other file that has the functionality before I put it in a main file of sorts.
"""

from pathlib import Path
from file_diff_patch import create_handler

# Create a handler instance
handler = create_handler()

# Create patch  (check file to prove success)
handler.create_patch_file(
    Path('fileA.txt'),
    Path('fileB.txt'),
    Path('changes.patch')
)

# Apply patch   (check file to prove success)
patched_text, success = handler.apply_patch(
    Path('fileA.txt'),
    Path('changes.patch'),
    Path('patched_fileA.txt')
)

# Get a patch preview as string     (and I'm going to print it here so we can see)
patch_preview = handler.get_patch_preview(
    Path('fileA.txt'),
    Path('fileB.txt')
)
print(patch_preview)