import os
from pathlib import Path

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.openai import OpenAIChat
from agno.tools.workspace import Workspace
from agno.tools.github import GithubTools
from github import Github, GithubException
from src.clickup import (
    add_description_to_task,
    create_task,
    get_task_decription,
    get_tasks_with_status,
    move_task_to_status,
)


def _get_github_api_key() -> str:
    """Obtém a chave do ambiente ou do arquivo .env da aplicação."""
    api_key = os.getenv("GITHUB_API_KEY")
    if api_key:
        return api_key

    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and key.strip() == "GITHUB_API_KEY":
                api_key = value.strip().strip('"').strip("'")
                if api_key:
                    os.environ["GITHUB_API_KEY"] = api_key
                    return api_key

    raise RuntimeError("GITHUB_API_KEY não está configurada")



def list_clickup_tasks(view_id: str, status_name: str = "") -> list[dict]:
    """Lista tarefas de uma view do ClickUp, opcionalmente filtradas por status."""
    return get_tasks_with_status(view_id, status_name or None)


def get_clickup_task_description(task_id: str) -> str | None:
    """Busca a descrição de uma tarefa do ClickUp pelo ID."""
    return get_task_decription(task_id)


def update_clickup_task_status(task_id: str, status_name: str) -> bool:
    """Move uma tarefa do ClickUp para o status informado."""
    return move_task_to_status(task_id, status_name)


def update_clickup_task_description(task_id: str, description: str) -> bool:
    """Atualiza a descrição de uma tarefa do ClickUp."""
    return add_description_to_task(task_id, description)


def create_clickup_task(
    list_id: str,
    task_name: str,
    description: str = "",
    status: str = "PENDENTE",
) -> str | None:
    """Cria uma tarefa na lista ClickUp indicada e retorna seu ID."""
    return create_task(list_id, task_name, description, status)


def get_pull_request_ci(repo_name: str, pr_number: int) -> dict:
    """Consulta checks e status de CI do commit mais recente de uma PR.

    repo_name deve ter o formato owner/repositório.
    """
    try:
        repo = Github(_get_github_api_key()).get_repo(repo_name)
        pr = repo.get_pull(pr_number)
        commit = repo.get_commit(pr.head.sha)
        checks = [
            {"name": check.name, "status": check.status,
             "conclusion": check.conclusion, "url": check.html_url}
            for check in commit.get_check_runs()
        ]
        combined = commit.get_combined_status()
        statuses = [
            {"context": status.context, "state": status.state,
             "url": status.target_url, "description": status.description}
            for status in combined.statuses
        ]
        return {"pr_url": pr.html_url, "pr_state": pr.state,
                "head_sha": pr.head.sha, "checks": checks,
                "combined_status": combined.state, "statuses": statuses}
    except GithubException as error:
        return {"error": str(error)}


def _get_opencode_zen_api_key() -> str:
    """Obtém a chave do OpenCode Zen do ambiente ou do .env da aplicação."""
    api_key = os.getenv("OPENCODE_ZEN_API_KEY")
    if api_key:
        return api_key

    env_path = Path(__file__).resolve().parent.parent / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            key, separator, value = line.partition("=")
            if separator and key.strip() == "OPENCODE_ZEN_API_KEY":
                api_key = value.strip().strip('"').strip("'")
                if api_key:
                    os.environ["OPENCODE_ZEN_API_KEY"] = api_key
                    return api_key

    raise RuntimeError("OPENCODE_ZEN_API_KEY não está configurada")


triagem_agent = Agent(
    name="triagem-agent",
    model=OpenAIChat(
        id=os.getenv("OPENCODE_ZEN_MODEL", "deepseek-v4.1-flash"),
        api_key=_get_opencode_zen_api_key(),
        base_url="https://opencode.ai/zen/v1",
    ),
    db=SqliteDb(db_file="agent-triagem.db"),
    tools=[
        Workspace(
            ".",
            allowed=["read", "list", "search", "shell"],
            confirm=["write", "edit", "move", "delete"],
        ),
        list_clickup_tasks,
        get_clickup_task_description,
        update_clickup_task_status,
        update_clickup_task_description,
        create_clickup_task,
    ],
    enable_agentic_memory=True,
    add_history_to_context=True,
    num_history_runs=3,
    markdown=True,
)


review_agent = Agent(
    name="review-agent",
    model=OpenAIChat(
        id=os.getenv("OPENCODE_ZEN_MODEL", "deepseek-v4.1-flash"),
        api_key=_get_opencode_zen_api_key(),
        base_url="https://opencode.ai/zen/v1",
    ),
    db=SqliteDb(db_file="agent-review.db"),
    instructions=[
        "Revise a tarefa do ClickUp comparando sua descrição e critérios de aceitação com evidências da implementação no GitHub.",
        "Para consultar arquivos locais, use as ferramentas de leitura, listagem e busca do workspace. Para consultar o repositório da tarefa, prefira as ferramentas do GitHub; o workspace local pode não ser o repositório da tarefa.",
        "Localize a PR aberta correspondente no repositório clickhero-dev/fury-app-v2; confirme a relação com a tarefa, examine as alterações e os comentários e consulte o CI do commit mais recente com get_pull_request_ci.",
        "Verifique se houve bloqueios ou pendências na implementação e na análise de qualidade. Não presuma que não houve bloqueios quando faltarem evidências; informe o que não foi possível verificar.",
        "Só considere o CI verde quando houver evidência de checks ou status e todos os resultados aplicáveis estiverem concluídos com sucesso. Checks ausentes, pendentes, falhos ou inacessíveis não confirmam CI verde.",
        "Relate a URL e o commit da PR, o estado do CI, os requisitos atendidos, eventuais bloqueios e as evidências ou lacunas. Não declare a entrega concluída se algum critério não puder ser confirmado.",
        "Se não estiver completo, mova a tarefa do clickup para o status `IMPLEMENT`e explique na descrição o que está pendente e os motivos para a não conclusão.",
        "Se estiver completa mova para o status `WAITING_PR_APPROVAL`."
        "Observações: Por momento, pode ignorar a jornada-real de integração contínua. Pois, ela está sendo simulada e não impacta diretamente na revisão da implementação.",
    ],
    tools=[
        Workspace(".", allowed=["read", "list", "search"]),
        list_clickup_tasks,
        get_clickup_task_description,
        update_clickup_task_status,
        update_clickup_task_description,
        create_clickup_task,
        GithubTools(
            access_token=_get_github_api_key(),
            include_tools=["get_pull_requests", "get_pull_request_with_details",
                           "get_pull_request_changes", "get_file_content",
                           "search_code", "search_issues_and_prs"],
        ),
        get_pull_request_ci,
    ],
    enable_agentic_memory=True,
    add_history_to_context=True,
    num_history_runs=3,
    markdown=True,
)
