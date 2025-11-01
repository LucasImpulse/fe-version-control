"""
Module for providing a simple graphical user interface for the version control system.
This module provides dialog windows for creating, viewing, comparing, and restoring versions.
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable

class BaseDialog(tk.Toplevel):
    """Base class for all dialogs in the version control UI."""
    
    def __init__(self, parent, title, width=400, height=300):
        """
        Initialize a new dialog.
        
        Args:
            parent: Parent window
            title: Dialog title
            width: Dialog width
            height: Dialog height
        """
        super().__init__(parent)
        self.parent = parent
        self.title(title)
        
        # Center the dialog
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.geometry(f'{width}x{height}+{x}+{y}')
        
        # Make dialog modal
        self.transient(parent)
        self.grab_set()
        
        # Add some padding
        self.frame = ttk.Frame(self, padding="10")
        self.frame.pack(fill=tk.BOTH, expand=True)
        
        # Dialog-specific content will be added by subclasses
        self.create_widgets()
        
        # Add OK/Cancel buttons at the bottom
        self.button_frame = ttk.Frame(self.frame)
        self.button_frame.pack(fill=tk.X, side=tk.BOTTOM, pady=(10, 0))
        
        self.ok_button = ttk.Button(self.button_frame, text="OK", command=self.on_ok, width=10)
        self.ok_button.pack(side=tk.RIGHT, padx=(5, 0))
        
        self.cancel_button = ttk.Button(self.button_frame, text="Cancel", command=self.on_cancel, width=10)
        self.cancel_button.pack(side=tk.RIGHT)
        
        # Configure basic styling for the window
        self.configure_styles()
        
        # Wait for window to be destroyed
        self.wait_window(self)
    
    def configure_styles(self):
        """Configure ttk styles for consistent appearance."""
        style = ttk.Style()
        style.configure("TButton", padding=5)
        style.configure("TFrame", background="#f0f0f0")
        style.configure("TLabel", background="#f0f0f0", font=("Arial", 10))
        style.configure("TEntry", font=("Arial", 10))
        style.configure("Heading.TLabel", font=("Arial", 12, "bold"))
    
    def create_widgets(self):
        """Create dialog-specific widgets. To be overridden by subclasses."""
        pass
    
    def on_ok(self):
        """Handle OK button press. To be overridden by subclasses."""
        self.destroy()
    
    def on_cancel(self):
        """Handle Cancel button press."""
        self.result = None
        self.destroy()

class CreateVersionDialog(BaseDialog):
    """Dialog for creating a new version."""
    
    def __init__(self, parent, file_path: Path, on_create: Callable[[str], None]):
        """
        Initialize a new version creation dialog.
        
        Args:
            parent: Parent window
            file_path: Path to the file being versioned
            on_create: Callback function to call with the version description when OK is pressed
        """
        self.file_path = file_path
        self.on_create = on_create
        self.description = ""
        super().__init__(parent, f"Create Version - {file_path.name}", 500, 200)
    
    def create_widgets(self):
        """Create dialog-specific widgets."""
        # Add a heading
        heading_label = ttk.Label(self.frame, text="Create New Version", style="Heading.TLabel")
        heading_label.pack(fill=tk.X, pady=(0, 10))
        
        # Add a file info label
        file_info = ttk.Label(self.frame, text=f"File: {self.file_path}")
        file_info.pack(fill=tk.X, pady=(0, 10))
        
        # Add a description entry field
        desc_frame = ttk.Frame(self.frame)
        desc_frame.pack(fill=tk.X, pady=(0, 10))
        
        desc_label = ttk.Label(desc_frame, text="Description:")
        desc_label.pack(side=tk.LEFT, padx=(0, 5))
        
        self.desc_entry = ttk.Entry(desc_frame, width=50)
        self.desc_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.desc_entry.focus_set()  # Set focus to the entry field
    
    def on_ok(self):
        """Handle OK button press."""
        self.description = self.desc_entry.get()
        self.on_create(self.description)
        self.destroy()

class VersionHistoryDialog(BaseDialog):
    """Dialog for viewing version history."""
    
    def __init__(self, parent, file_path: Path, versions: List[Dict[str, Any]], on_restore: Optional[Callable[[int], None]] = None,
                 on_export: Optional[Callable[[int], None]] = None, on_compare: Optional[Callable[[int, int], None]] = None):
        """
        Initialize a version history dialog.
        
        Args:
            parent: Parent window
            file_path: Path to the file
            versions: List of version metadata
            on_restore: Optional callback for restoring a version
            on_export: Optional callback for exporting a version
            on_compare: Optional callback for comparing versions
        """
        self.file_path = file_path
        self.versions = versions
        self.on_restore = on_restore
        self.on_export = on_export
        self.on_compare = on_compare
        self.selected_version = None
        super().__init__(parent, f"Version History - {file_path.name}", 700, 400)
    
    def create_widgets(self):
        """Create dialog-specific widgets."""
        # Add a heading
        heading_label = ttk.Label(self.frame, text="Version History", style="Heading.TLabel")
        heading_label.pack(fill=tk.X, pady=(0, 10))
        
        # Add file info
        file_info = ttk.Label(self.frame, text=f"File: {self.file_path}")
        file_info.pack(fill=tk.X, pady=(0, 10))
        
        # Create a frame for the version list and scrollbar
        list_frame = ttk.Frame(self.frame)
        list_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Create a treeview for the version list
        columns = ("Version", "Date", "Time", "Description")
        self.version_tree = ttk.Treeview(list_frame, columns=columns, show="headings", selectmode="browse")
        
        # Configure column headings
        for col in columns:
            self.version_tree.heading(col, text=col)
        
        # Configure column widths
        self.version_tree.column("Version", width=60, anchor="center")
        self.version_tree.column("Date", width=100, anchor="center")
        self.version_tree.column("Time", width=100, anchor="center")
        self.version_tree.column("Description", width=400)
        
        # Add a scrollbar
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.version_tree.yview)
        self.version_tree.configure(yscrollcommand=scrollbar.set)
        
        # Pack the treeview and scrollbar
        self.version_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Populate the treeview
        self._populate_version_list()
        
        # Bind select event
        self.version_tree.bind("<<TreeviewSelect>>", self._on_version_selected)
        
        # Add action buttons above OK/Cancel
        action_frame = ttk.Frame(self.frame)
        action_frame.pack(fill=tk.X, pady=(0, 10))
        
        if self.on_restore:
            restore_button = ttk.Button(action_frame, text="Restore", command=self._on_restore, width=15)
            restore_button.pack(side=tk.LEFT, padx=(0, 5))
        
        if self.on_export:
            export_button = ttk.Button(action_frame, text="Export", command=self._on_export, width=15)
            export_button.pack(side=tk.LEFT, padx=(0, 5))
        
        if self.on_compare and len(self.versions) > 1:
            compare_button = ttk.Button(action_frame, text="Compare", command=self._on_compare, width=15)
            compare_button.pack(side=tk.LEFT, padx=(0, 5))
    
    def _populate_version_list(self):
        """Populate the version list with data."""
        # Clear existing items
        for item in self.version_tree.get_children():
            self.version_tree.delete(item)
        
        # Add versions to the list
        for version in self.versions:
            # Parse timestamp
            try:
                timestamp = datetime.datetime.fromisoformat(version["timestamp"])
                date_str = timestamp.strftime("%Y-%m-%d")
                time_str = timestamp.strftime("%H:%M:%S")
            except (ValueError, KeyError):
                date_str = "Unknown"
                time_str = "Unknown"
            
            # Insert into treeview
            self.version_tree.insert("", "end", values=(
                version["version_number"],
                date_str,
                time_str,
                version.get("description", "")
            ))
    
    def _on_version_selected(self, event):
        """Handle version selection."""
        selection = self.version_tree.selection()
        if selection:
            item = selection[0]
            values = self.version_tree.item(item, "values")
            if values:
                self.selected_version = int(values[0])  # Version number
    
    def _on_restore(self):
        """Handle restore button press."""
        if self.selected_version is not None and self.on_restore:
            # Confirm with user
            confirm = messagebox.askyesno(
                "Confirm Restore",
                f"Are you sure you want to restore the file to version {self.selected_version}?\n"
                "This will overwrite the current file.",
                parent=self
            )
            if confirm:
                self.on_restore(self.selected_version)
                self.destroy()
        else:
            messagebox.showinfo("No Selection", "Please select a version to restore.", parent=self)
    
    def _on_export(self):
        """Handle export button press."""
        if self.selected_version is not None and self.on_export:
            # Get export file path
            export_path = filedialog.asksaveasfilename(
                parent=self,
                title="Export Version",
                initialdir=self.file_path.parent,
                initialfile=f"{self.file_path.stem}_v{self.selected_version}{self.file_path.suffix}",
                defaultextension=self.file_path.suffix
            )
            if export_path:
                self.on_export(self.selected_version, Path(export_path))
                self.destroy()
        else:
            messagebox.showinfo("No Selection", "Please select a version to export.", parent=self)
    
    def _on_compare(self):
        """Handle compare button press."""
        if self.selected_version is not None and self.on_compare:
            # Show dialog to select second version
            CompareVersionDialog(self, self.versions, self.selected_version, self.on_compare)

class CompareVersionDialog(BaseDialog):
    """Dialog for selecting versions to compare."""
    
    def __init__(self, parent, versions: List[Dict[str, Any]], first_version: int, on_compare: Callable[[int, int], None]):
        """
        Initialize a compare dialog.
        
        Args:
            parent: Parent window
            versions: List of version metadata
            first_version: The first version selected for comparison
            on_compare: Callback for comparing versions
        """
        self.versions = versions
        self.first_version = first_version
        self.on_compare = on_compare
        self.second_version = None
        super().__init__(parent, "Compare Versions", 400, 250)
    
    def create_widgets(self):
        """Create dialog-specific widgets."""
        # Add a heading
        heading_label = ttk.Label(self.frame, text="Compare Versions", style="Heading.TLabel")
        heading_label.pack(fill=tk.X, pady=(0, 10))
        
        # Add first version info
        first_version_label = ttk.Label(self.frame, text=f"First Version: {self.first_version}")
        first_version_label.pack(fill=tk.X, pady=(0, 10))
        
        # Add second version selection
        select_frame = ttk.Frame(self.frame)
        select_frame.pack(fill=tk.X, pady=(0, 10))
        
        second_version_label = ttk.Label(select_frame, text="Second Version:")
        second_version_label.pack(side=tk.LEFT, padx=(0, 5))
        
        # Create a dropdown with available versions (excluding the first version)
        version_options = []
        version_values = []
        for version in self.versions:
            v_num = version["version_number"]
            if v_num != self.first_version:
                try:
                    timestamp = datetime.datetime.fromisoformat(version["timestamp"])
                    date_str = timestamp.strftime("%Y-%m-%d %H:%M")
                except (ValueError, KeyError):
                    date_str = "Unknown"
                
                option_text = f"Version {v_num} ({date_str})"
                version_options.append(option_text)
                version_values.append(v_num)
        
        self.selected_var = tk.StringVar()
        if version_options:
            self.selected_var.set(version_options[0])
        
        self.version_dropdown = ttk.Combobox(select_frame, textvariable=self.selected_var, values=version_options, state="readonly", width=30)
        self.version_dropdown.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        # Store the mapping from option text to version number
        self.version_mapping = dict(zip(version_options, version_values))
    
    def on_ok(self):
        """Handle OK button press."""
        selected_option = self.selected_var.get()
        if selected_option in self.version_mapping:
            self.second_version = self.version_mapping[selected_option]
            self.on_compare(self.first_version, self.second_version)
        else:
            messagebox.showinfo("No Selection", "Please select a version to compare with.", parent=self)
        self.destroy()

class CompareResultDialog(BaseDialog):
    """Dialog for displaying comparison results."""
    
    def __init__(self, parent, file_path: Path, version1: int, version2: int, diff_text: str):
        """
        Initialize a comparison result dialog.
        
        Args:
            parent: Parent window
            file_path: Path to the file being compared
            version1: First version number
            version2: Second version number
            diff_text: The diff text to display
        """
        self.file_path = file_path
        self.version1 = version1
        self.version2 = version2
        self.diff_text = diff_text
        super().__init__(parent, f"Version Comparison - {file_path.name}", 800, 600)
    
    def create_widgets(self):
        """Create dialog-specific widgets."""
        # Add a heading
        heading_label = ttk.Label(self.frame, text=f"Comparing Version {self.version1} with Version {self.version2}", style="Heading.TLabel")
        heading_label.pack(fill=tk.X, pady=(0, 10))
        
        # Add file info
        file_info = ttk.Label(self.frame, text=f"File: {self.file_path}")
        file_info.pack(fill=tk.X, pady=(0, 10))
        
        # Create a frame for the diff text and scrollbars
        diff_frame = ttk.Frame(self.frame)
        diff_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Create a text widget for the diff
        self.diff_text_widget = tk.Text(diff_frame, wrap=tk.NONE, font=("Courier", 10))
        
        # Add scrollbars
        y_scrollbar = ttk.Scrollbar(diff_frame, orient="vertical", command=self.diff_text_widget.yview)
        x_scrollbar = ttk.Scrollbar(diff_frame, orient="horizontal", command=self.diff_text_widget.xview)
        self.diff_text_widget.configure(yscrollcommand=y_scrollbar.set, xscrollcommand=x_scrollbar.set)
        
        # Pack the text widget and scrollbars
        self.diff_text_widget.grid(row=0, column=0, sticky="nsew")
        y_scrollbar.grid(row=0, column=1, sticky="ns")
        x_scrollbar.grid(row=1, column=0, sticky="ew")
        
        # Configure the grid
        diff_frame.grid_rowconfigure(0, weight=1)
        diff_frame.grid_columnconfigure(0, weight=1)
        
        # Insert the diff text
        self.diff_text_widget.insert(tk.END, self.diff_text)
        
        # Configure syntax highlighting
        self._highlight_diff()
        
        # Make text read-only
        self.diff_text_widget.config(state=tk.DISABLED)
    
    def _highlight_diff(self):
        """Apply syntax highlighting to the diff text."""
        self.diff_text_widget.tag_configure("addition", foreground="green")
        self.diff_text_widget.tag_configure("removal", foreground="red")
        self.diff_text_widget.tag_configure("header", foreground="blue")
        
        # Process line by line
        for i, line in enumerate(self.diff_text.split('\n')):
            line_start = f"{i+1}.0"
            line_end = f"{i+1}.end"
            
            if line.startswith('+'):
                self.diff_text_widget.tag_add("addition", line_start, line_end)
            elif line.startswith('-'):
                self.diff_text_widget.tag_add("removal", line_start, line_end)
            elif line.startswith('@'):
                self.diff_text_widget.tag_add("header", line_start, line_end)

def create_version_gui(parent, file_path: Path, version_manager, diff_patch_handler):
    """
    Create a version management GUI for a file.
    
    Args:
        parent: Parent window (can be None for a new Tk instance)
        file_path: Path to the file to manage
        version_manager: Instance of VersionHistoryManager
        diff_patch_handler: Instance of DiffPatchHandler
        
    Returns:
        The main window instance
    """
    # If no parent, create a new Tk instance
    if parent is None:
        root = tk.Tk()
        root.withdraw()  # Hide the root window
    else:
        root = parent
    
    # Function to create a new version
    def create_version(description):
        try:
            version_manager.create_version(file_path, description)
            messagebox.showinfo("Success", "Version created successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to create version: {str(e)}")
    
    # Function to restore a version
    def restore_version(version_number):
        try:
            version_manager.restore_version(file_path, version_number)
            messagebox.showinfo("Success", f"File restored to version {version_number}.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to restore version: {str(e)}")
    
    # Function to export a version
    def export_version(version_number, output_path):
        try:
            version_manager.export_version(file_path, version_number, output_path)
            messagebox.showinfo("Success", f"Version {version_number} exported successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to export version: {str(e)}")
    
    # Function to compare versions
    def compare_versions(version1, version2):
        try:
            diff = version_manager.get_diff_between_versions(file_path, version1, version2)
            CompareResultDialog(root, file_path, version1, version2, diff)
        except Exception as e:
            messagebox.showerror("Error", f"Failed to compare versions: {str(e)}")
    
    # Detect command from arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "create":
            # Show create version dialog
            CreateVersionDialog(root, file_path, create_version)
        
        elif command == "history":
            # Get versions and show history dialog
            try:
                versions = version_manager.get_versions(file_path)
                if versions:
                    VersionHistoryDialog(root, file_path, versions, restore_version, export_version, compare_versions)
                else:
                    messagebox.showinfo("No Versions", f"No version history found for {file_path.name}. Create a version first.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to retrieve version history: {str(e)}")
        
        elif command == "compare":
            # Get versions and show history dialog with compare functionality highlighted
            try:
                versions = version_manager.get_versions(file_path)
                if len(versions) > 1:
                    VersionHistoryDialog(root, file_path, versions, None, None, compare_versions)
                else:
                    messagebox.showinfo("Not Enough Versions", 
                                        f"Need at least 2 versions to compare. Found {len(versions)} versions for {file_path.name}.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to retrieve version history: {str(e)}")
        
        elif command == "restore":
            # Get versions and show history dialog with restore functionality highlighted
            try:
                versions = version_manager.get_versions(file_path)
                if versions:
                    VersionHistoryDialog(root, file_path, versions, restore_version, None, None)
                else:
                    messagebox.showinfo("No Versions", f"No version history found for {file_path.name}. Create a version first.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to retrieve version history: {str(e)}")
        
        elif command == "export":
            # Get versions and show history dialog with export functionality highlighted
            try:
                versions = version_manager.get_versions(file_path)
                if versions:
                    VersionHistoryDialog(root, file_path, versions, None, export_version, None)
                else:
                    messagebox.showinfo("No Versions", f"No version history found for {file_path.name}. Create a version first.")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to retrieve version history: {str(e)}")
    
    if parent is None:
        root.mainloop()
    
    return root
