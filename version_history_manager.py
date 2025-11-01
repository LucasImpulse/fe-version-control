import os
from pathlib import Path
import datetime
import json
from typing import List, Dict, Any, Optional
import logging

class VersionHistoryManager:
    """
    Manages version history for files using hidden files in the same directory.
    Works with the DiffPatchHandler to store versions efficiently using patches.
    """
    
    def __init__(self, diff_patch_handler):
        """
        Initialize the version history manager with a reference to the diff/patch handler.
        
        Args:
            diff_patch_handler: Instance of DiffPatchHandler to handle creating/applying patches
        """
        self.dph = diff_patch_handler
        self.version_folder_suffix = ".versions"
        self.metadata_filename = ".metadata.json"
        self.patch_filename_template = "v{}.patch"
        
    def _get_version_dir(self, file_path: Path) -> Path:
        """
        Get the directory where versions for a file are stored.
        
        Args:
            file_path: Path to the original file
        
        Returns:
            Path to the directory where versions are stored
        """
        parent_dir = file_path.parent
        
        # Always use the full filename regardless of extension
        # This is the key change - we're making sure we use the EXACT filename
        full_name = file_path.name
        
        # Debug information
        logging.debug(f"Creating version directory for file: {file_path}")
        logging.debug(f"File parent: {parent_dir}")
        logging.debug(f"File name: {full_name}")
        
        # Construct the version directory path
        version_dir = parent_dir / f"{full_name}{self.version_folder_suffix}"
        logging.debug(f"New version directory path: {version_dir}")
        
        # For backward compatibility, check if old-style directory exists
        old_style_dir = parent_dir / f"{file_path.stem}{self.version_folder_suffix}"
        logging.debug(f"Checking for old-style directory: {old_style_dir}")
        
        if old_style_dir.exists() and not version_dir.exists():
            logging.info(f"Found old-style version directory: {old_style_dir}")
            # Migrate the old directory to the new format
            try:
                shutil.move(str(old_style_dir), str(version_dir))
                logging.info(f"Successfully migrated version directory from {old_style_dir} to {version_dir}")
            except Exception as e:
                logging.warning(f"Migration failed, using existing directory: {str(e)}")
                return old_style_dir
        
        return version_dir
    
    def _ensure_version_dir(self, file_path: Path) -> Path:
        """
        Ensure the version directory exists for a file.
        
        Args:
            file_path: Path to the original file
        
        Returns:
            Path to the version directory
        """
        version_dir = self._get_version_dir(file_path)
        if not version_dir.exists():
            os.makedirs(version_dir, exist_ok=True)
            # On Windows, set the folder as hidden
            if os.name == 'nt':
                import ctypes
                ctypes.windll.kernel32.SetFileAttributesW(str(version_dir), 2)  # 2 is FILE_ATTRIBUTE_HIDDEN
        
        # Ensure metadata file exists
        metadata_path = version_dir / self.metadata_filename
        if not metadata_path.exists():
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump({"versions": []}, f)
        
        return version_dir
        
    def create_version(self, file_path: Path, description: str = "") -> int:
        """
        Create a new version of the file.
        
        Args:
            file_path: Path to the file to version
            description: Optional description of this version
            
        Returns:
            The version number created
            
        Raises:
            FileNotFoundError: If the file doesn't exist
            IOError: If there's an error reading or writing files
        """
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        # Ensure version directory exists
        version_dir = self._ensure_version_dir(file_path)
        metadata_path = version_dir / self.metadata_filename
        
        # Load existing metadata
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        # Determine new version number
        current_versions = metadata["versions"]
        new_version_num = 1
        if current_versions:
            new_version_num = max(v["version_number"] for v in current_versions) + 1
        
        # Create patch from previous version (or empty file if first version)
        new_patch_filename = self.patch_filename_template.format(new_version_num)
        new_patch_path = version_dir / new_patch_filename
        
        # If this is the first version, create patch from empty file to current file
        if new_version_num == 1:
            empty_file_path = version_dir / ".empty"
            with open(empty_file_path, 'w', encoding='utf-8') as f:
                pass
            
            # Create patch between empty file and current file
            self.dph.create_patch_file(empty_file_path, file_path, new_patch_path)
            
            # Clean up empty file
            empty_file_path.unlink()
        else:
            # Find the previous version's content
            prev_version = self._get_file_at_version(file_path, new_version_num - 1)
            
            # Create temporary file with previous version
            temp_prev_path = version_dir / ".temp_prev"
            with open(temp_prev_path, 'w', encoding='utf-8') as f:
                f.write(prev_version)
            
            # Create patch between previous version and current file
            self.dph.create_patch_file(temp_prev_path, file_path, new_patch_path)
            
            # Clean up temporary file
            temp_prev_path.unlink()
        
        # Add version metadata
        timestamp = datetime.datetime.now().isoformat()
        version_info = {
            "version_number": new_version_num,
            "timestamp": timestamp,
            "description": description,
            "patch_file": new_patch_filename,
            "original_filename": file_path.name
        }
        
        metadata["versions"].append(version_info)
        
        # Save updated metadata
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
        
        return new_version_num
        
    def get_versions(self, file_path: Path) -> List[Dict[str, Any]]:
        """
        Get a list of all versions for a file.
        
        Args:
            file_path: Path to the file
            
        Returns:
            List of version metadata
            
        Raises:
            FileNotFoundError: If the file or its version history doesn't exist
        """
        version_dir = self._get_version_dir(file_path)
        metadata_path = version_dir / self.metadata_filename
        
        if not metadata_path.exists():
            return []
        
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        # Return versions in descending order (newest first)
        return sorted(metadata["versions"], key=lambda v: v["version_number"], reverse=True)
        
    def _get_file_at_version(self, file_path: Path, version_number: int) -> str:
        """
        Get the content of a file at a specific version.
        
        Args:
            file_path: Path to the file
            version_number: The version number to retrieve
            
        Returns:
            The content of the file at the specified version
            
        Raises:
            FileNotFoundError: If the file or version doesn't exist
            ValueError: If the version number is invalid
        """
        versions = self.get_versions(file_path)
        if not versions:
            raise FileNotFoundError(f"No version history for {file_path}")
        
        # Find all versions up to and including the requested version
        versions_to_apply = [v for v in versions if v["version_number"] <= version_number]
        if not versions_to_apply:
            raise ValueError(f"Version {version_number} not found for {file_path}")
        
        # Sort versions in ascending order for applying patches sequentially
        versions_to_apply.sort(key=lambda v: v["version_number"])
        
        # Start with an empty file
        version_dir = self._get_version_dir(file_path)
        temp_file_path = version_dir / ".temp_reconstruct"
        with open(temp_file_path, 'w', encoding='utf-8') as f:
            pass
        
        # Apply patches sequentially
        for version in versions_to_apply:
            patch_file_path = version_dir / version["patch_file"]
            output_path = version_dir / ".temp_output"
            
            # Apply this patch
            self.dph.apply_patch(temp_file_path, patch_file_path, output_path)
            
            # Replace temp with output for next iteration
            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            with open(temp_file_path, 'w', encoding='utf-8') as f:
                f.write(content)
                
            # Clean up output
            output_path.unlink()
        
        # Read final content
        with open(temp_file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Clean up
        temp_file_path.unlink()
        
        return content
    
    def restore_version(self, file_path: Path, version_number: int) -> bool:
        """
        Restore a file to a specific version.
        
        Args:
            file_path: Path to the file
            version_number: The version to restore
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            FileNotFoundError: If the file or version doesn't exist
            ValueError: If the version number is invalid
            IOError: If there's an error writing to the file
        """
        # Get content of the file at the specified version
        content = self._get_file_at_version(file_path, version_number)
        
        # Write to the original file
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except IOError as e:
            raise IOError(f"Error restoring file {file_path}: {str(e)}")
            
    def export_version(self, file_path: Path, version_number: int, output_path: Path) -> bool:
        """
        Export a specific version to a new file.
        
        Args:
            file_path: Path to the original file
            version_number: The version to export
            output_path: Path where to save the exported version
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            FileNotFoundError: If the file or version doesn't exist
            ValueError: If the version number is invalid
            IOError: If there's an error writing to the output file
        """
        # Get content of the file at the specified version
        content = self._get_file_at_version(file_path, version_number)
        
        # Write to the output file
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True
        except IOError as e:
            raise IOError(f"Error exporting to file {output_path}: {str(e)}")
            
    def delete_version(self, file_path: Path, version_number: int) -> bool:
        """
        Delete a specific version.
        
        Args:
            file_path: Path to the file
            version_number: The version to delete
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            FileNotFoundError: If the file or version doesn't exist
            ValueError: If the version number is invalid or is the only version
            IOError: If there's an error updating metadata
        """
        versions = self.get_versions(file_path)
        if not versions:
            raise FileNotFoundError(f"No version history for {file_path}")
            
        # Find the version to delete
        version_to_delete = None
        for v in versions:
            if v["version_number"] == version_number:
                version_to_delete = v
                break
                
        if not version_to_delete:
            raise ValueError(f"Version {version_number} not found for {file_path}")
            
        # Don't allow deleting the only version
        if len(versions) == 1:
            raise ValueError("Cannot delete the only version")
            
        # Remove from metadata
        version_dir = self._get_version_dir(file_path)
        metadata_path = version_dir / self.metadata_filename
        
        with open(metadata_path, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
            
        metadata["versions"] = [v for v in metadata["versions"] if v["version_number"] != version_number]
        
        # Save updated metadata
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)
            
        # Delete the patch file
        patch_file_path = version_dir / version_to_delete["patch_file"]
        if patch_file_path.exists():
            patch_file_path.unlink()
            
        return True
    
    def get_diff_between_versions(self, file_path: Path, version1: int, version2: int) -> str:
        """
        Get a human-readable diff between two versions.
        
        Args:
            file_path: Path to the file
            version1: First version to compare
            version2: Second version to compare
            
        Returns:
            A string containing the diff in a readable format
            
        Raises:
            FileNotFoundError: If the file or versions don't exist
            ValueError: If the version numbers are invalid
        """
        # Get content of both versions
        content1 = self._get_file_at_version(file_path, version1)
        content2 = self._get_file_at_version(file_path, version2)
        
        # Create temporary files
        version_dir = self._get_version_dir(file_path)
        temp_file1 = version_dir / ".temp_v1"
        temp_file2 = version_dir / ".temp_v2"
        
        with open(temp_file1, 'w', encoding='utf-8') as f:
            f.write(content1)
            
        with open(temp_file2, 'w', encoding='utf-8') as f:
            f.write(content2)
            
        # Generate diff
        diff = self.dph.get_patch_preview(temp_file1, temp_file2)
        
        # Clean up
        temp_file1.unlink()
        temp_file2.unlink()
        
        return diff

def create_version_manager(diff_patch_handler) -> VersionHistoryManager:
    """
    Factory function to create a new VersionHistoryManager instance.
    
    Args:
        diff_patch_handler: An instance of DiffPatchHandler to use for diff/patch operations
        
    Returns:
        VersionHistoryManager: A new instance of the manager
    """
    return VersionHistoryManager(diff_patch_handler)
