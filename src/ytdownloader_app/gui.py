"""Graphical interface for downloading YouTube playlists."""

from __future__ import annotations

import threading
import tkinter as tk
from pathlib import Path
from queue import Empty, Queue
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from typing import Tuple

from .downloader import download_playlist


class DownloadApp(tk.Tk):
    """Tk based GUI that coordinates playlist downloads."""

    def __init__(self) -> None:
        super().__init__()
        self.title("YouTube Playlist Downloader")
        self.geometry("640x420")

        self.url_var = tk.StringVar()
        default_output = Path.home() / "Downloads"
        self.output_var = tk.StringVar(value=str(default_output))

        self._build_interface()

        self._queue: "Queue[Tuple[str, str]]" = Queue()
        self._downloading = False
        self.after(100, self._process_queue)

    # ------------------------------------------------------------------
    # Interface helpers
    def _build_interface(self) -> None:
        padding = {"padx": 10, "pady": 5}

        main_frame = ttk.Frame(self)
        main_frame.pack(fill=tk.BOTH, expand=True)

        url_label = ttk.Label(main_frame, text="Link da playlist:")
        url_label.grid(row=0, column=0, sticky=tk.W, **padding)

        url_entry = ttk.Entry(main_frame, textvariable=self.url_var, width=70)
        url_entry.grid(row=0, column=1, columnspan=2, sticky=tk.EW, **padding)

        path_label = ttk.Label(main_frame, text="Pasta de destino:")
        path_label.grid(row=1, column=0, sticky=tk.W, **padding)

        path_entry = ttk.Entry(main_frame, textvariable=self.output_var, width=55)
        path_entry.grid(row=1, column=1, sticky=tk.EW, **padding)

        browse_button = ttk.Button(
            main_frame, text="Procurar", command=self._choose_directory
        )
        browse_button.grid(row=1, column=2, sticky=tk.E, **padding)

        self.download_button = ttk.Button(
            main_frame, text="Baixar playlist", command=self._start_download
        )
        self.download_button.grid(row=2, column=1, sticky=tk.E, **padding)

        self.log_widget = ScrolledText(main_frame, height=14, state=tk.DISABLED)
        self.log_widget.grid(row=3, column=0, columnspan=3, sticky=tk.NSEW, **padding)

        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(3, weight=1)

    # ------------------------------------------------------------------
    # UI callbacks
    def _choose_directory(self) -> None:
        if self._downloading:
            return
        directory = filedialog.askdirectory(title="Selecione uma pasta")
        if directory:
            self.output_var.set(directory)

    def _start_download(self) -> None:
        if self._downloading:
            return

        playlist_url = self.url_var.get().strip()
        output_dir = self.output_var.get().strip()

        if not playlist_url:
            messagebox.showerror("Erro", "Informe o link da playlist do YouTube.")
            return

        if not output_dir:
            messagebox.showerror("Erro", "Informe a pasta onde os vídeos serão salvos.")
            return

        self._downloading = True
        self.download_button.config(state=tk.DISABLED)
        self._append_log("Iniciando downloads...")

        thread = threading.Thread(
            target=self._run_download,
            args=(playlist_url, output_dir),
            daemon=True,
        )
        thread.start()

    def _run_download(self, playlist_url: str, output_dir: str) -> None:
        try:
            download_playlist(
                playlist_url,
                output_dir,
                progress_callback=self._queue_message,
            )
            self._queue.put(("done", "Downloads concluídos."))
        except Exception as exc:  # pragma: no cover - surfaced via message box
            self._queue.put(("error", str(exc)))

    # ------------------------------------------------------------------
    # Queue helpers
    def _process_queue(self) -> None:
        try:
            while True:
                kind, message = self._queue.get_nowait()
                if kind == "log":
                    self._append_log(message)
                elif kind == "error":
                    self._append_log(message)
                    messagebox.showerror("Erro no download", message)
                    self._reset_state()
                elif kind == "done":
                    self._append_log(message)
                    messagebox.showinfo("Concluído", message)
                    self._reset_state()
                else:
                    self._append_log(message)
        except Empty:
            pass

        self.after(100, self._process_queue)

    def _reset_state(self) -> None:
        self._downloading = False
        self.download_button.config(state=tk.NORMAL)

    def _append_log(self, text: str) -> None:
        self.log_widget.configure(state=tk.NORMAL)
        self.log_widget.insert(tk.END, text + "\n")
        self.log_widget.see(tk.END)
        self.log_widget.configure(state=tk.DISABLED)

    def _queue_message(self, kind: str, message: str) -> None:
        self._queue.put((kind, message))


def main() -> None:
    app = DownloadApp()
    app.mainloop()


if __name__ == "__main__":
    main()
