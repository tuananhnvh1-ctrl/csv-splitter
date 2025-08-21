import tkinter as tk
from tkinter import filedialog, messagebox
import csv
import threading
from pathlib import Path
import math

class CSVSplitterApp:
    """
    A desktop application for splitting large CSV files into smaller chunks.

    This application provides a user-friendly graphical interface built with
    Tkinter. It is designed to handle large files efficiently by streaming
    them line-by-line, ensuring that the entire file is never loaded into
    memory. A key feature is its use of a separate thread for file
    processing, which keeps the GUI responsive even during intensive
    operations like row counting and file splitting.

    Features:
    - Select source CSV and output folder via dialogs.
    - Specify the number of records per split file.
    - Automatically counts total records in the source file in the background.
    - Automatically detects the CSV delimiter.
    - Handles potential file encoding errors gracefully.
    - Provides real-time status updates to the user.
    - Validates user input and file/folder selections.
    """

    def __init__(self, root):
        """
        Initializes the main application window and its widgets.

        Args:
            root: The root Tkinter window.
        """
        self.root = root
        self.root.title("CSV File Splitter")
        self.root.geometry("500x280")
        self.root.resizable(False, False)

        # --- Instance Variables ---
        self.source_file_path = tk.StringVar()
        self.output_folder_path = tk.StringVar()
        self.records_per_file = tk.StringVar(value="100000")
        self.status_text = tk.StringVar(value="Ready. Select a source file.")
        self.total_records = 0
        self.is_processing = False

        # --- GUI Setup ---
        main_frame = tk.Frame(root, padx=15, pady=15)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # --- Source File Selection ---
        source_frame = tk.Frame(main_frame)
        source_frame.pack(fill=tk.X, pady=5)
        tk.Label(source_frame, text="Source CSV File:").pack(side=tk.LEFT)
        tk.Button(source_frame, text="Select...", command=self.select_source_file).pack(side=tk.RIGHT)
        source_entry = tk.Entry(source_frame, textvariable=self.source_file_path, state='readonly')
        source_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 5))

        # --- Output Folder Selection ---
        output_frame = tk.Frame(main_frame)
        output_frame.pack(fill=tk.X, pady=5)
        tk.Label(output_frame, text="Output Folder:").pack(side=tk.LEFT)
        tk.Button(output_frame, text="Select...", command=self.select_output_folder).pack(side=tk.RIGHT)
        output_entry = tk.Entry(output_frame, textvariable=self.output_folder_path, state='readonly')
        output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(26, 5))

        # --- Records Per File Input ---
        records_frame = tk.Frame(main_frame)
        records_frame.pack(fill=tk.X, pady=10)
        tk.Label(records_frame, text="Records Per Split File:").pack(side=tk.LEFT)
        records_entry = tk.Entry(records_frame, textvariable=self.records_per_file, width=15)
        records_entry.pack(side=tk.LEFT, padx=(5, 0))

        # --- Start Button ---
        self.start_button = tk.Button(main_frame, text="Start Splitting", command=self.start_splitting_thread, font=('Helvetica', 10, 'bold'), height=2)
        self.start_button.pack(fill=tk.X, pady=10)

        # --- Status Label ---
        status_label = tk.Label(main_frame, textvariable=self.status_text, bd=1, relief=tk.SUNKEN, anchor=tk.W, padx=5, pady=5)
        status_label.pack(fill=tk.X, side=tk.BOTTOM)

    def select_source_file(self):
        """Opens a file dialog to select a CSV file and starts row counting."""
        path = filedialog.askopenfilename(
            title="Select Source CSV File",
            filetypes=[("CSV Files", "*.csv"), ("All files", "*.*")]
        )
        if path:
            self.source_file_path.set(path)
            self.status_text.set("Counting rows in source file...")
            # Start row counting in a background thread to not freeze the GUI
            threading.Thread(target=self._count_rows, daemon=True).start()

    def select_output_folder(self):
        """Opens a directory dialog to select an output folder."""
        path = filedialog.askdirectory(title="Select Output Folder")
        if path:
            self.output_folder_path.set(path)

    def _update_status(self, message):
        """Helper function to update status text from any thread."""
        self.status_text.set(message)

    def _count_rows(self):
        """
        Counts the data rows in the selected CSV file.
        This method is intended to be run in a background thread.
        """
        try:
            file_path = self.source_file_path.get()
            with open(file_path, 'r', encoding='utf-8') as f:
                # sum(1 for line in f) is a memory-efficient way to count lines
                # We subtract 1 for the header row
                self.total_records = sum(1 for _ in f) - 1
            self._update_status(f"Source file has {self.total_records:,} records. Ready to split.")
        except UnicodeDecodeError:
            try:
                # Retry with a more lenient encoding if UTF-8 fails
                with open(file_path, 'r', encoding='utf-8', errors='replace') as f:
                    self.total_records = sum(1 for _ in f) - 1
                self._update_status(f"Source file has {self.total_records:,} records (Note: encoding issues detected).")
            except Exception as e:
                self._update_status(f"Error counting rows: {e}")
                self.total_records = 0
        except Exception as e:
            self._update_status(f"Error counting rows: {e}")
            self.total_records = 0

    def start_splitting_thread(self):
        """
        Validates inputs and starts the file splitting process in a new thread.
        """
        # --- Input Validation ---
        source_path = self.source_file_path.get()
        if not source_path:
            messagebox.showerror("Error", "Please select a source CSV file.")
            return

        output_path = self.output_folder_path.get()
        if not output_path:
            messagebox.showerror("Error", "Please select an output folder.")
            return

        try:
            records_val = int(self.records_per_file.get())
            if records_val <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Records per split file must be a positive integer.")
            return

        # Disable the button to prevent multiple clicks
        self._toggle_processing_state(True)

        # Run the splitting logic in a separate thread
        threading.Thread(target=self._split_file, daemon=True).start()

    def _toggle_processing_state(self, is_processing):
        """
        Toggles the UI state between processing and idle.

        Args:
            is_processing (bool): True if processing is starting, False if it's ending.
        """
        self.is_processing = is_processing
        state = tk.DISABLED if is_processing else tk.NORMAL
        self.start_button.config(state=state)
        text = "Processing..." if is_processing else "Start Splitting"
        self.start_button.config(text=text)

    def _split_file(self):
        """
        The core logic for splitting the CSV file.
        This method is designed to be run in a background thread.
        """
        try:
            source_p = Path(self.source_file_path.get())
            output_p = Path(self.output_folder_path.get())
            records_per_split = int(self.records_per_file.get())

            # --- File Handling with Error Management ---
            try:
                source_file = open(source_p, 'r', newline='', encoding='utf-8')
            except UnicodeDecodeError:
                self._update_status("UTF-8 decode error. Retrying with lenient encoding.")
                source_file = open(source_p, 'r', newline='', encoding='utf-8', errors='replace')

            # --- Delimiter Detection ---
            try:
                dialect = csv.Sniffer().sniff(source_file.read(2048))
                source_file.seek(0)
                delimiter = dialect.delimiter
                self._update_status("Detected delimiter: '{}'".format(delimiter))
            except csv.Error:
                delimiter = ',' # Default to comma if detection fails
                self._update_status("Could not detect delimiter. Defaulting to comma.")

            reader = csv.reader(source_file, delimiter=delimiter)

            # --- Header and File Setup ---
            header = next(reader)
            file_index = 1
            rows_written_in_current_file = 0
            total_files_to_create = math.ceil(self.total_records / records_per_split)
            output_file = None
            writer = None

            # --- Main Splitting Loop ---
            for i, row in enumerate(reader):
                # If it's the start of a new file
                if rows_written_in_current_file == 0:
                    output_filename = f"{source_p.stem}_part_{file_index}{source_p.suffix}"
                    current_output_path = output_p / output_filename
                    self._update_status(f"Creating file {file_index} of {total_files_to_create}...")

                    # Close the previous file if it exists
                    if output_file:
                        output_file.close()

                    output_file = open(current_output_path, 'w', newline='', encoding='utf-8')
                    writer = csv.writer(output_file, delimiter=delimiter)
                    writer.writerow(header)

                writer.writerow(row)
                rows_written_in_current_file += 1

                # If the current file is full, reset for the next one
                if rows_written_in_current_file == records_per_split:
                    rows_written_in_current_file = 0
                    file_index += 1

            self._update_status(f"Splitting complete! {total_files_to_create} files created.")

        except FileNotFoundError:
            messagebox.showerror("Error", "Source file not found. Please check the path.")
            self._update_status("Error: Source file not found.")
        except PermissionError:
            messagebox.showerror("Error", "Permission denied. Check if you have rights to write to the output folder.")
            self._update_status("Error: Permission denied.")
        except Exception as e:
            messagebox.showerror("An Unexpected Error Occurred", f"Details: {e}")
            self._update_status(f"An error occurred: {e}")
        finally:
            # --- Cleanup ---
            if 'source_file' in locals() and source_file:
                source_file.close()
            if 'output_file' in locals() and output_file:
                output_file.close()
            # Re-enable the button on the main thread
            self.root.after(0, self._toggle_processing_state, False)


if __name__ == "__main__":
    root = tk.Tk()
    app = CSVSplitterApp(root)
    root.mainloop()
