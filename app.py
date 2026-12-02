from __future__ import annotations

import queue
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from memory_optimizer import OUTPUT_NAME, desktop_directory, write_memory


class MemoryOptimizerApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Optimizador de memoria para agentes")
        self.root.minsize(620, 220)
        self.events: queue.Queue[tuple[str, str]] = queue.Queue()

        frame = ttk.Frame(root, padding=18)
        frame.grid(row=0, column=0, sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text="Ruta de archivo o carpeta:",
            font=("", 10, "bold"),
        ).grid(row=0, column=0, sticky="w")
        self.path_entry = ttk.Entry(frame)
        self.path_entry.grid(row=1, column=0, sticky="ew", pady=(6, 12))
        self.path_entry.bind("<Return>", lambda _event: self.generate())

        self.generate_button = ttk.Button(
            frame, text="Generar MemoriaOptimizada.md", command=self.generate
        )
        self.generate_button.grid(row=2, column=0, sticky="w")

        self.status = tk.StringVar(
            value=(
                f"El resultado se guardará en el Escritorio como {OUTPUT_NAME}. "
                "Se reemplazará la versión anterior."
            )
        )
        ttk.Label(
            frame,
            textvariable=self.status,
            wraplength=570,
            justify="left",
        ).grid(row=3, column=0, sticky="w", pady=(14, 0))

        self.root.after(100, self._poll_events)

    def generate(self) -> None:
        raw_path = self.path_entry.get().strip().strip('"')
        if not raw_path:
            messagebox.showerror("Falta la ruta", "Escribe la ruta de un archivo o carpeta.")
            return

        source = Path(raw_path).expanduser()
        self.generate_button.configure(state="disabled")
        self.status.set("Procesando archivos localmente...")

        def worker() -> None:
            try:
                output = desktop_directory() / OUTPUT_NAME
                result = write_memory(source, output)
            except Exception as exc:
                self.events.put(("error", str(exc)))
            else:
                self.events.put(
                    (
                        "success",
                        f"Memoria generada en:\n{output}\n"
                        f"Archivos de texto procesados: "
                        f"{sum(record.error is None for record in result.records)}; "
                        f"no leídos: {sum(record.error is not None for record in result.records)}.",
                    )
                )

        threading.Thread(target=worker, daemon=True).start()

    def _poll_events(self) -> None:
        try:
            event, message = self.events.get_nowait()
        except queue.Empty:
            self.root.after(100, self._poll_events)
            return

        self.generate_button.configure(state="normal")
        self.status.set(message)
        if event == "error":
            messagebox.showerror("No se pudo generar la memoria", message)
        else:
            messagebox.showinfo("Memoria generada", message)
        self.root.after(100, self._poll_events)


def main() -> None:
    root = tk.Tk()
    MemoryOptimizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
