"""
Module for handling file differences and patches using Google's diff-match-patch library with my own touches added.
Officially: It provides functionality to create patches between files, apply patches, and generate patch previews.
Simply: It gives the main program the main things we need to implement version control.

PS: Before I uploaded this to my repo I honestly tried my best with difflib and patch or patch_ng and it didn't work.
"""

from typing import Tuple, Optional
from pathlib import Path
import diff_match_patch as dmp_module

class DiffPatchHandler:
    """Handles file diffing and patching operations using diff-match-patch."""
    
    def __init__(self):
        """Initialize the diff-match-patch instance."""
        self.dmp = dmp_module.diff_match_patch()
    
    def _read_file(self, file_path: Path) -> str:
        """
        Read and return the contents of a file.
        
        Args:
            file_path: Path to the file to read
            
        Returns:
            str: File contents as string
            
        Raises:
            FileNotFoundError: If there's no such file
            IOError: If there's an error reading the file
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                return file.read()
        except FileNotFoundError:
            raise FileNotFoundError(f"File not found: {file_path}")
        except IOError as e:
            raise IOError(f"Error reading file {file_path}: {str(e)}")

    def _write_file(self, file_path: Path, content: str) -> None:
        """
        Write content to a file.
        
        Args:
            file_path: Path where file exists to write to
            content: String content to write
            
        Raises:
            IOError: If there's an error writing the file
        """
        try:
            with open(file_path, 'w', encoding='utf-8') as file:
                file.write(content)
        except IOError as e:
            raise IOError(f"Error writing file {file_path}: {str(e)}")

    def create_patch_file(self, file_a_path: Path, file_b_path: Path, patch_path: Path) -> None:
        """
        Create a patch file from the differences between two files.
        
        Args:
            file_a_path: Path to the original file
            file_b_path: Path to the modified file
            patch_path: Path where to save the patch file
            
        Raises:
            FileNotFoundError: If either input file doesn't exist
            IOError: If there's an error reading or writing files
        """
        text_a = self._read_file(file_a_path)
        text_b = self._read_file(file_b_path)
        
        patches = self.dmp.patch_make(text_a, text_b)
        patch_text = self.dmp.patch_toText(patches)
        
        self._write_file(patch_path, patch_text)

    def apply_patch(self, file_path: Path, patch_path: Path, output_path: Path) -> Tuple[str, bool]:
        """
        Apply a patch file to the original file and save the result.
        
        Args:
            file_path: Path to the file to patch
            patch_path: Path to the patch file
            output_path: Path where to save the patched file
            
        Returns:
            Tuple[str, bool]: A tuple containing the patched text and a boolean indicating
                            whether all patches were applied successfully
            
        Raises:
            FileNotFoundError: If either input file doesn't exist
            IOError: If there's an error reading or writing files
        """
        text = self._read_file(file_path)
        patch_text = self._read_file(patch_path)
        
        patches = self.dmp.patch_fromText(patch_text)
        patched_text, results = self.dmp.patch_apply(patches, text)
        
        self._write_file(output_path, patched_text)
        return patched_text, all(results)

    def get_patch_preview(self, file_a_path: Path, file_b_path: Path) -> str:
        """
        Generate a patch preview string without creating a file.
        
        Args:
            file_a_path: Path to the original file
            file_b_path: Path to the modified file
            
        Returns:
            str: The patch text that would be written to a patch file
            
        Raises:
            FileNotFoundError: If either input file doesn't exist
            IOError: If there's an error reading files
        """
        text_a = self._read_file(file_a_path)
        text_b = self._read_file(file_b_path)
        
        patches = self.dmp.patch_make(text_a, text_b)
        return self.dmp.patch_toText(patches)

def create_handler() -> DiffPatchHandler:
    """
    Factory function to create a new DiffPatchHandler instance.
    
    Returns:
        DiffPatchHandler: A new instance of the handler
    """
    return DiffPatchHandler()