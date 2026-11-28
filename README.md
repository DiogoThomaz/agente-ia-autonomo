# Agente de desenvolvimento autônomo

Este projeto acompanha tarefas do ClickUp e coordena agentes para triagem, implementação, análise de qualidade e revisão de alterações no GitHub. O processo usa Agno com OpenCode Zen para a triagem e delega etapas de desenvolvimento ao Codex CLI.

## Como funciona

O `main.py` executa as etapas abaixo em sequência e, ao terminar o ciclo, aguarda 10 minutos antes de recomeçar:

1. **Triagem:** busca tarefas em `PENDENTE`, move cada uma para `TRIAGEM` e avalia escopo, complexidade, dependências, incerteza e validação. Tarefas simples são encaminhadas para `IMPLEMENT`; as difíceis, para `HUMAN_REVIEW`.
2. **Implementação:** busca tarefas em `IMPLEMENT` e solicita ao Codex que planeje e implemente a tarefa, abra uma PR para `hmg` e verifique CI e conflitos. Se a execução do Codex terminar com sucesso, o processo move a tarefa para `QUALITY_ANALYSIS`.
3. **Análise de qualidade:** busca tarefas em `QUALITY_ANALYSIS` e solicita ao Codex testes e verificações da implementação. Se a execução terminar com sucesso, move a tarefa para `IMPLEMENT_REVIEW`.
4. **Revisão:** busca tarefas em `IMPLEMENT_REVIEW` e solicita ao Codex que revise a entrega e as evidências, registre o parecer e encaminhe o card conforme a decisão.

O ciclo pode alterar tarefas, código e pull requests reais. O Codex é executado sem sandbox e sem pedir aprovações; use-o somente em ambientes e repositórios nos quais essa autonomia seja desejada. O retorno de sucesso da execução é baseado na saída do processo do Codex e não substitui a conferência dos resultados externos.

## Configuração

São necessários Python 3.10 ou superior, Git e Codex CLI instalado no `PATH` e autenticado. Também são necessários acesso ao ClickUp, ao GitHub e ao OpenCode Zen, além de um checkout Git do projeto que receberá as alterações. O fluxo de implementação pressupõe uma branch `hmg` no repositório de destino e solicita o uso da skill `flow-plannig-ia`; confira a disponibilidade e o nome da skill no ambiente Codex.

Crie um ambiente virtual e instale as dependências usadas pelo projeto:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install agno PyGithub requests sqlalchemy openai
```

Não há arquivo de dependências versionado; as versões não estão fixadas.

Copie o exemplo de configuração e preencha as credenciais no arquivo local:

```bash
cp .env.example .env
```

- `CLICKUP_API_KEY`: token do ClickUp com acesso à view e às tarefas.
- `GITHUB_API_KEY`: token do GitHub com acesso ao repositório e às PRs.
- `OPENCODE_ZEN_API_KEY`: chave de acesso ao OpenCode Zen.

Essas credenciais são lidas do ambiente ou do `.env` na raiz. As configurações opcionais listadas em `.env.example`, como `CODEX_WORKDIR` e os modelos, devem ser exportadas no ambiente do processo. Por exemplo:

```bash
export CODEX_WORKDIR=/caminho/para/repositorio-de-destino
```

O identificador da view do ClickUp está definido em `BOARD_ID` em `src/workflow_code.py`; ajuste-o no código para a view desejada. O caminho padrão do repositório de destino também é específico do ambiente original, então configure `CODEX_WORKDIR`. A configuração existente inclui referências ao repositório `clickhero-dev/fury-app-v2` e à branch `hmg`; revise-as antes de usar outro projeto.

## Execução e testes

Para iniciar o ciclo contínuo:

```bash
python main.py
```

Interrompa com `Ctrl+C`. O script `e2e.py` executa diretamente a etapa de implementação e pode operar sobre tarefas reais; não é uma suíte de testes isolada.

Para executar os testes unitários disponíveis:

```bash
python -m unittest discover -s tests -v
```

Os arquivos `.env`, ambientes virtuais e bancos SQLite locais são ignorados pelo Git. O banco armazena dados de execução dos agentes no diretório de trabalho.
