from __future__ import annotations

import os
from pathlib import Path

import requests

API_BASE_URL = "https://api.clickup.com/api/v2"
REQUEST_TIMEOUT_SECONDS = 15


def _get_api_key() -> str:
    """Obtém o token do ambiente ou do .env na raiz da aplicação."""
    api_key = os.getenv("CLICKUP_API_KEY")
    if api_key:
        return api_key

    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and key.strip() == "CLICKUP_API_KEY":
                api_key = value.strip().strip('"').strip("'")
                if api_key:
                    os.environ["CLICKUP_API_KEY"] = api_key
                    return api_key

    raise RuntimeError("CLICKUP_API_KEY não está configurada")


def _headers(*, json_content: bool = False) -> dict[str, str]:
    headers = {
        "Authorization": _get_api_key(),
        "Accept": "application/json",
    }
    if json_content:
        headers["Content-Type"] = "application/json"
    return headers


def get_tasks_with_status(view_id: str, status_name: str | None = None) -> list[dict]:
    """Retorna as tarefas de uma view, opcionalmente filtradas por status.

    A URL do board deve fornecer o ID completo da view, por exemplo:
    ``6-901717485435-2``. A API de views não aceita o filtro ``status``;
    o filtro é aplicado localmente sobre o campo ``task.status.status``.
    """
    tasks: list[dict] = []
    page = 0

    try:
        while True:
            response = requests.get(
                f"{API_BASE_URL}/view/{view_id}/task",
                headers=_headers(),
                params={"page": page},
                timeout=REQUEST_TIMEOUT_SECONDS,
            )
            response.raise_for_status()

            payload = response.json()
            tasks.extend(payload.get("tasks", []))
            if payload.get("last_page", True):
                break
            page += 1
    except (requests.RequestException, ValueError) as error:
        print(f"Erro ao buscar tarefas do ClickUp: {error}")
        return []

    if not status_name:
        return tasks

    expected_status = status_name.casefold()
    return [
        task
        for task in tasks
        if task.get("status", {}).get("status", "").casefold() == expected_status
    ]


def get_task_decription(task_id: str) -> str | None:
    """Retorna a descrição de uma tarefa pelo ID.

    O nome da função mantém exatamente a grafia solicitada: ``decription``.
    """
    try:
        response = requests.get(
            f"{API_BASE_URL}/task/{task_id}",
            headers=_headers(),
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json().get("description")
    except (requests.RequestException, ValueError) as error:
        print(f"Erro ao buscar descrição da tarefa no ClickUp: {error}")
        return None


def move_task_to_status(task_id: str, status_name: str) -> bool:
    """Move uma tarefa para um status pelo nome exato configurado no ClickUp."""
    try:
        response = requests.put(
            f"{API_BASE_URL}/task/{task_id}",
            headers=_headers(json_content=True),
            json={"status": status_name},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return True
    except requests.RequestException as error:
        print(f"Erro ao mover tarefa no ClickUp: {error}")
        return False


def add_description_to_task(task_id: str, description: str) -> bool:
    """Atualiza a descrição de uma tarefa no ClickUp."""
    try:
        response = requests.put(
            f"{API_BASE_URL}/task/{task_id}",
            headers=_headers(json_content=True),
            json={"description": description},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return True
    except requests.RequestException as error:
        print(f"Erro ao atualizar descrição da tarefa no ClickUp: {error}")
        return False

def create_task(list_id: str, task_name: str, description: str = "", status: str = "PENDENTE") -> str | None:
    """
    Cria uma nova tarefa em uma lista do ClickUp.

    Args:
        list_id (str): ID da lista onde a tarefa será criada.
        task_name (str): Nome da tarefa.
        description (str, optional): Descrição da tarefa. Padrão é "".
        status (str, optional): Status inicial da tarefa. Padrão é "PENDENTE".

    Returns:
        str | None: ID da tarefa criada ou None em caso de erro.
    """
    try:
        response = requests.post(
            f"{API_BASE_URL}/list/{list_id}/task",
            headers=_headers(json_content=True),
            json={
                "name": task_name,
                "description": description,
                "status": status,
            },
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return response.json().get("id")
    except requests.RequestException as error:
        print(f"Erro ao criar tarefa no ClickUp: {error}")
        return None
