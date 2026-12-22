"""Small desktop interface for previewing and applying the demo media plan."""
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import threading
import json
from media_deploy import run


def main():
    root = tk.Tk()
    root.title("MediaUpdater — synthetic demo")
    root.geometry("820x480")
    config = tk.StringVar(value=str(Path("sample_config.json").resolve()))
    frame = ttk.Frame(root, padding=16)
    frame.pack(fill="both", expand=True)
    ttk.Label(frame, text="Deployment configuration (JSON)").pack(anchor="w")
    field = ttk.Frame(frame)
    field.pack(fill="x", pady=(4, 12))
    ttk.Entry(field, textvariable=config).pack(side="left", fill="x", expand=True)
    def browse():
        p = filedialog.askopenfilename(filetypes=[("JSON config", "*.json")])
        if p:
            config.set(p)
    ttk.Button(field, text="Browse", command=browse).pack(side="left", padx=6)
    output = tk.Text(frame, wrap="word", state="disabled")
    buttons = ttk.Frame(frame)
    buttons.pack(fill="x", pady=(0, 8))
    def show(value):
        output.configure(state="normal")
        output.delete("1.0", "end")
        output.insert("1.0", value)
        output.configure(state="disabled")
        preview.configure(state="normal")
        deploy.configure(state="normal")
    def execute(apply):
        if apply and not messagebox.askyesno("Apply deployment", "Copy or replace files in the configured sample endpoints?"):
            return
        path = Path(config.get())
        preview.configure(state="disabled")
        deploy.configure(state="disabled")
        def worker():
            try:
                value = json.dumps(run(path, apply=apply), indent=2)
            except Exception as exc:
                value = str(exc)
            root.after(0, lambda: show(value))
        threading.Thread(target=worker, daemon=True).start()
    preview = ttk.Button(buttons, text="Preview", command=lambda: execute(False))
    preview.pack(side="left", padx=(0, 6))
    deploy = ttk.Button(buttons, text="Apply", command=lambda: execute(True))
    deploy.pack(side="left")
    output.pack(fill="both", expand=True)
    root.mainloop()


if __name__ == "__main__":
    main()
