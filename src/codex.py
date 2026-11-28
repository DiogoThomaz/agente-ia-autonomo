from __future__ import annotations

import os
import shutil
import subprocess
import threading
from pathlib import Path


DEFAULT_TIMEOUT_SECONDS = 1800
CLICKUP_SKILL_PATH = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "clickup-api" / "SKILL.md"


def _load_clickup_skill() -> str:
    """Load the repository's ClickUp API instructions for delegated Codex runs."""
    try:
        return CLICKUP_SKILL_PATH.read_text(encoding="utf-8")
    except OSError as error:
        print(f"Não foi possível carregar a skill do ClickUp: {error}")
        return ""


def codex_complete_task(
    task_description: str,
    model: str | None = None,
    instructions: str = "",
    workdir: str | Path | None = None,
    timeout: int = DEFAULT_TIMEOUT_SECONDS,
) -> bool:
    """Delegates a task to Codex CLI and returns whether it completed successfully.

    Codex must run inside a Git repository. The working directory can be supplied
    explicitly or through ``CODEX_WORKDIR``.
    """
    codex_bin = shutil.which("codex")
    if not codex_bin:
        print("Codex CLI não encontrado no PATH")
        return False

    target_dir = Path(workdir or os.getenv("CODEX_WORKDIR", Path.cwd())).expanduser().resolve()
    if not target_dir.is_dir():
        print(f"Diretório do Codex não encontrado: {target_dir}")
        return False

    git_check = subprocess.run(
        ["git", "-C", str(target_dir), "rev-parse", "--show-toplevel"],
        capture_output=True,
        text=True,
        check=False,
    )
    if git_check.returncode != 0:
        print(f"O diretório do Codex não é um repositório Git: {target_dir}")
        return False

    clickup_skill = _load_clickup_skill()
    prompt = "\n\n".join(
        part.strip()
        for part in (
            task_description,
            instructions,
            "Instruções do projeto para acesso ao ClickUp:\n" + clickup_skill if clickup_skill else "",
        )
        if part.strip()
    )
    command = [
        codex_bin,
        "--dangerously-bypass-approvals-and-sandbox",
        "--dangerously-bypass-hook-trust",
        "exec",
        "--cd",
        str(target_dir),
    ]
    if model:
        command.extend(["--model", model])
    command.append("-")

    process: subprocess.Popen[str] | None = None
    output_thread: threading.Thread | None = None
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
            process.stdin.write(prompt)
            process.stdin.close()

        def forward_output() -> None:
            if process is None or process.stdout is None:
                return
            for line in process.stdout:
                print(line, end="", flush=True)

        output_thread = threading.Thread(target=forward_output, daemon=True)
        output_thread.start()

        return_code = process.wait(timeout=timeout)
        output_thread.join(timeout=5)
        return return_code == 0
    except subprocess.TimeoutExpired:
        print(f"Codex excedeu o timeout de {timeout}s", flush=True)
        if process is not None:
            process.kill()
            process.wait()
        if output_thread is not None:
            output_thread.join(timeout=5)
        return False
    except OSError as error:
        print(f"Erro ao iniciar o Codex: {error}")
        return False
