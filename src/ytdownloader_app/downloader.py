"""Utilities to download YouTube playlists using yt_dlp."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Iterable, Optional

from yt_dlp import YoutubeDL

ProgressCallback = Optional[Callable[[str, str], None]]


def _notify(callback: ProgressCallback, kind: str, message: str) -> None:
    if callback:
        callback(kind, message)


def _sanitize_stem(stem: str) -> str:
    """Return a filesystem-friendly stem replacing whitespace with underscores."""
    sanitized = re.sub(r"\s+", "_", stem.strip())
    sanitized = re.sub(r"[^\w\-.]", "_", sanitized, flags=re.UNICODE)
    sanitized = sanitized.strip("._")
    return sanitized or "video"


def _rename_with_sanitized_name(path: Path) -> Path:
    """Rename *path* so that its stem is sanitized.

    Spaces are replaced with underscores and unsupported characters are coerced
    to underscores. If a file with the sanitized name already exists a
    numerical suffix is appended.
    """

    sanitized_stem = _sanitize_stem(path.stem)
    target = path.with_name(f"{sanitized_stem}{path.suffix}")
    counter = 1
    while target.exists() and target != path:
        target = path.with_name(f"{sanitized_stem}_{counter}{path.suffix}")
        counter += 1
    if target != path:
        path.rename(target)
    return target


def _iter_new_files(directory: Path, before: Iterable[Path]) -> Iterable[Path]:
    known = {p.resolve() for p in before}
    for item in directory.iterdir():
        if item.is_file() and item.resolve() not in known and item.suffix != ".part":
            yield item


def download_playlist(
    playlist_url: str,
    destination: str,
    progress_callback: ProgressCallback = None,
) -> None:
    """Download every video in *playlist_url* to *destination*.

    Parameters
    ----------
    playlist_url:
        URL of the YouTube playlist.
    destination:
        Directory where the downloaded files should be stored.
    progress_callback:
        Optional callable receiving ``(kind, message)`` updates used by the UI.
    """

    if not playlist_url:
        raise ValueError("O link da playlist não pode ser vazio.")

    destination_path = Path(destination).expanduser().resolve()
    destination_path.mkdir(parents=True, exist_ok=True)

    _notify(
        progress_callback,
        "log",
        f"Iniciando download da playlist em '{destination_path}'.",
    )

    existing_files = [p for p in destination_path.iterdir() if p.is_file()]

    def hook(data: dict) -> None:
        status = data.get("status")
        info = data.get("info_dict") or {}
        title = info.get("title")
        if status == "downloading" and title:
            _notify(progress_callback, "log", f"Baixando: {title}")
        elif status == "finished":
            filename = data.get("filename")
            if filename:
                _notify(
                    progress_callback,
                    "log",
                    f"Download concluído: {Path(filename).name}",
                )
        elif status == "error":
            _notify(progress_callback, "log", "Ocorreu um erro durante o download.")

    ydl_opts = {
        "ignoreerrors": True,
        "outtmpl": {"default": "%(title)s.%(ext)s"},
        "paths": {"home": str(destination_path)},
        "progress_hooks": [hook],
        "format": "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "merge_output_format": "mp4",
        "postprocessors": [
            {
                "key": "FFmpegVideoConvertor",
                "preferedformat": "mp4",
            }
        ],
        "noplaylist": False,
    }

    with YoutubeDL(ydl_opts) as ydl:
        ydl.download([playlist_url])

    for path in _iter_new_files(destination_path, existing_files):
        final_path = _rename_with_sanitized_name(path)
        _notify(progress_callback, "log", f"Arquivo salvo: {final_path.name}")

    _notify(progress_callback, "log", "Downloads finalizados.")
