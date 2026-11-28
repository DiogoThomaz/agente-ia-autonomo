from __future__ import annotations

import os
import queue
import shutil
import subprocess
import threading
import time
from pathlib import Path


DEFAULT_TIMEOUT_SECONDS = 1800
DEFAULT_MODEL = "gpt-5.6-terra"
DEFAULT_WORKDIR = "/home/diogo/fury-app-v2"
_STREAM_END = object()


def hermes_delegate_task(
    description: str,
    model: str | None = None,
    workdir: str | Path | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> bool:
    """Delegate a task to Hermes Agent and stream its output to this terminal."""
    hermes_bin = shutil.which("hermes")
    if not hermes_bin:
        print("Hermes CLI não encontrado no PATH")
        return False

    target_dir = Path(
        workdir or os.getenv("HERMES_WORKDIR") or os.getenv("CODEX_WORKDIR") or DEFAULT_WORKDIR
    ).expanduser().resolve()
    if not target_dir.is_dir():
        print(f"Diretório do Hermes não encontrado: {target_dir}")
        return False

    selected_model = model or os.getenv("HERMES_MODEL") or DEFAULT_MODEL
    command = [
        hermes_bin,
        "chat",
        "--query-file",
        "-",
        "--oneshot",
        "--quiet",
        "--yolo",
        "--model",
        selected_model,
        "--in",
        str(target_dir),
    ]

    process: subprocess.Popen[str] | None = None
    output_queue: queue.Queue[str | object] = queue.Queue()
    try:
        process = subprocess.Popen(
            command,
            cwd=target_dir,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        if process.stdin is not None:
            process.stdin.write(description)
            process.stdin.close()

        def forward_output() -> None:
            if process is None or process.stdout is None:
                output_queue.put(_STREAM_END)
                return
            for line in process.stdout:
                output_queue.put(line)
            output_queue.put(_STREAM_END)

        reader = threading.Thread(target=forward_output, daemon=True)
        reader.start()
        deadline = time.monotonic() + timeout
        stream_finished = False

        while not stream_finished:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                process.kill()
                process.wait()
                print(f"Hermes excedeu o timeout de {timeout}s")
                return False
            try:
                item = output_queue.get(timeout=min(remaining, 0.25))
            except queue.Empty:
                continue
            if item is _STREAM_END:
                stream_finished = True
            else:
                print(item, end="", flush=True)

        return_code = process.wait()
        reader.join(timeout=1)
        if return_code != 0:
            print(f"Hermes encerrou com código {return_code}")
            return False
        return True
    except OSError as error:
        print(f"Erro ao iniciar o Hermes: {error}")
        return False
