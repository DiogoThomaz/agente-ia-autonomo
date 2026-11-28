from __future__ import annotations

import os
from pathlib import Path

from agno.agent import Agent
from agno.models.openai import OpenAIChat
from agno.tools.github import GithubTools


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


def _get_opencode_zen_api_key() -> str:
    """Obtém a chave do OpenCode Zen do ambiente ou do arquivo .env."""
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


# A chave é resolvida antes da criação do agente para que GithubTools
# receba explicitamente o valor configurado no .env.
git_agent = Agent(
    model=OpenAIChat(
        id="deepseek-v4-flash",
        api_key=_get_opencode_zen_api_key(),
        base_url="https://opencode.ai/zen/v1",
    ),
    instructions=[
        "Use your tools to answer questions about the repo: clickhero-dev/fury-app-v2",
    ],
    tools=[
        GithubTools(
            access_token=_get_github_api_key(),
            include_tools=[
                "search_repositories",
                "get_repository",
                "list_repositories",
                "get_pull_requests",
                "list_issues",
                "create_issue",
                "close_issue",
            ]
        )
    ],
)
