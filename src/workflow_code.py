import os

import src.clickup as clickup
import src.codex as codex
import src.hermes as hermes
import src.agent as agent


BOARD_ID = "6-901717485435-2"

def execute_workflow_clickup_tickets():
    # BUSCA TASKS PENDENTES
    pending_tasks = clickup.get_tasks_with_status(BOARD_ID, "PENDENTE")

    print(f"Total de tarefas pendentes: {len(pending_tasks)}\n")
    for task in pending_tasks:
        task_id = task.get("id")
        task_name = task.get("name")
        description = clickup.get_task_decription(task_id)
        print("---------"*10)
        print(f"Tarefa ID: {task_id}, Nome: {task_name}, Descrição: {description}")


        try:
        # CODEX TRABALHA ATÉ ABRIR A PR
            if description:
                workdir = os.getenv("CODEX_WORKDIR", "/home/diogo/fury-app-v2")
                if not workdir:
                    print("CODEX_WORKDIR não está configurado; tarefa não delegada.")
                    continue

                # ATUALIZA STATUS DA TAREFA PARA EM PROGRESSO
                clickup.move_task_to_status(task_id, "SPEC")
                success = codex.codex_complete_task(
                    task_description=description,
                    model=os.getenv("CODEX_MODEL", "gpt-5.6-terra"),
                    workdir=workdir,
                    instructions="""
                    Crie uma branch a partir da branch hmg. Use uma worktree adequada para a tarefa.
                    Você está em execução autônoma: não peça confirmação, não pergunte “Posso executar?” e não ofereça as opções “sim”, “revisar o plano” ou “ajustar decisões”.
                    Considere as decisões e o plano recebidos como aprovados, escolha defaults seguros para detalhes menores e execute diretamente.
                    Só pare se houver um bloqueio objetivo, como credencial ausente, repositório inacessível, conflito que exija decisão humana ou risco irreversível fora do escopo.
                    Com base na descrição da tarefa, crie um plano e execute o que for necessário para completá-la.
                    Ao final, abra um Pull Request com as alterações realizadas.
                    """
                )

                if success:
                    print(f"Tarefa ID: {task_id} concluída com sucesso.")
                    clickup.move_task_to_status(task_id, "IMPLEMENT_REVIEW")

                else:
                    print(f"Falha ao concluir a tarefa ID: {task_id}.")
        except Exception as e:
            print(f"Erro ao processar a tarefa ID: {task_id}: {e}")
            clickup.move_task_to_status(task_id, "HUMAN_REVIEW")

def workflow_triagem_decisions():
    triage_tasks = clickup.get_tasks_with_status(BOARD_ID, "PENDENTE")

    print(f"Total de tarefas em triagem: {len(triage_tasks)}\n")

    for task in triage_tasks:
            task_id = task.get("id")
            task_name = task.get("name")
            description = clickup.get_task_decription(task_id)
            print("---------"*10)
            print(f"Tarefa ID: {task_id}, Nome: {task_name}, Descrição: {description}")
            try:
                clickup.move_task_to_status(task_id, "TRIAGEM")
                agent.triagem_agent.print_response(
                    input=(
                        "Faça somente a triagem de dificuldade desta tarefa; não implemente nem altere o conteúdo dela.\n\n"
                        "Tarefa do ClickUp:\n"
                        f"ID: {task_id}\nNome: {task_name}\nDescrição: {description or '[sem descrição]'}\n\n"
                        "Atribua de 0 a 2 pontos em cada critério, usando a tarefa e sua descrição como evidência:\n"
                        "1. Escopo: 0 = mudança pequena e localizada; 1 = algumas partes relacionadas; 2 = ampla ou atravessa várias áreas.\n"
                        "2. Complexidade técnica: 0 = padrão conhecido e direto; 1 = lógica ou integração moderada; 2 = arquitetura, dados, concorrência ou comportamento complexo.\n"
                        "3. Dependências e impacto: 0 = isolada e baixo impacto; 1 = dependências ou impacto moderados; 2 = muitos sistemas, fluxo crítico ou alto risco de regressão.\n"
                        "4. Incerteza: 0 = requisitos e resultado claros; 1 = há detalhes a esclarecer; 2 = requisito ambíguo, investigação necessária ou decisão de produto/técnica em aberto.\n"
                        "5. Validação: 0 = fácil verificar com teste simples; 1 = exige vários testes ou cenários; 2 = difícil validar, requer ambiente/dados especiais ou envolve risco operacional.\n\n"
                        "Some os pontos (0 a 10) e classifique: 0–7 = SIMPLES; 8–10 = DIFÍCIL.\n"
                        "Se faltar descrição ou informação essencial para entender o pedido, marque incerteza como 2 e classifique como DIFÍCIL.\n"
                        "A decisão deve refletir o trabalho descrito, não apenas o tamanho do título. Não invente requisitos; explique brevemente as evidências e a pontuação por critério.\n\n"
                        "Você pode usar as tools do github, para avaliar se já existem recursos que possam ser reaproveitados na tarefa. Se houver, pode remover pontos da pontuação de escopo, pois o esforço necessário será menor.\n"
                        "Depois da análise, atualize o status desta tarefa usando a tool update_clickup_task_status: para SIMPLES use 'IMPLEMENT'; para DIFÍCIL use 'HUMAN_REVIEW'.\n"
                        "Confirme no resultado se a atualização do status teve sucesso e responda com: classificação, total, pontuação dos cinco critérios, justificativa curta e status aplicado."
                    ),
                )
            except Exception as e:
                print(f"Erro ao processar a tarefa {task_id}: {e}")
                clickup.move_task_to_status(task_id, "PENDENTE")

def workflow_implementation_decisions():
    implementation_tasks = clickup.get_tasks_with_status(BOARD_ID, "IMPLEMENT")

    print(f"Total de tarefas em implementação: {len(implementation_tasks)}\n")

    for task in implementation_tasks:
        task_id = task.get("id")
        task_name = task.get("name")
        description = clickup.get_task_decription(task_id)
        print("---------"*10)
        print(f"Tarefa ID: {task_id}, Nome: {task_name}, Descrição: {description}")

        workdir = os.getenv("CODEX_WORKDIR", "/home/diogo/fury-app-v2")
        if not workdir:
            print("CODEX_WORKDIR não está configurado; tarefa não delegada.")
            continue

        success = codex.codex_complete_task(
                    task_description=description,
                    model=os.getenv("CODEX_MODEL", "gpt-6.1-terra"),
                    workdir=workdir,
                    instructions=f"""
                        Use a skill flow-plannig-ia para criar um plano de implementação com base na descrição da tarefa.
                        Você deve tomar decisões com base nas informações disponíveis e nos critérios de implementação definidos, de forma autônoma.
                        Um humano te deu total permissão para executar as ações necessárias.
                        Monte um plano com as specs detalhadas da implementação. 
                        As specs devem ter critérios claros de aceitação e passos detalhados para a implementação.
                        Após concluir o plano, execute as ações necessárias para implementar a tarefa.
                        Após concluir a implementação, verifique se a tarefa foi completada com sucesso.
                        Abra um Pull Request para a branch hmg com o nome do ticket do clickup com {task_name} as alterações realizadas.
                        Garanta que o CI do github passe com sucesso antes de finalizar a tarefa. 
                        Garante que a pr não tenha conflitos e esteja atualizada com a branch hmg antes de finalizar.
                        Antes de iniciar, verifica se tem alguma pr aberta relacionada à tarefa no GitHub, e se houver, considere as alterações já realizadas antes de criar uma nova PR.
                        """
                    )
        if not success:
            print(f"Falha ao completar a tarefa {task_id}.")
        if success:
            print(f"Tarefa {task_id} completada com sucesso.")
            clickup.move_task_to_status(task_id, "QUALITY_ANALYSIS")

def workflow_quality_analysis_decisions():
    quality_analysis_tasks = clickup.get_tasks_with_status(BOARD_ID, "QUALITY_ANALYSIS")

    print(f"Total de tarefas em análise de qualidade: {len(quality_analysis_tasks)}\n")

    for task in quality_analysis_tasks:
        task_id = task.get("id")
        task_name = task.get("name")
        description = clickup.get_task_decription(task_id)
        print("---------"*10)
        print(f"Tarefa ID: {task_id}, Nome: {task_name}, Descrição: {description}")

        workdir = os.getenv("CODEX_WORKDIR", "/home/diogo/fury-app-v2")
        if not workdir:
            print("CODEX_WORKDIR não está configurado; tarefa não delegada.")
            continue
        success = codex.codex_complete_task(
            task_description=f"""
            Realise o teste e2e para o card {task_name} e id {task_id}, para garantir a qualidade da implementação.
            Garanta que todas as funcionalidades da implementação estejam funcionando corretamente.
            Resolva os problemas de merge e Conflitos no GitHub antes de finalizar o teste, garantindo que a PR esteja 100% pronta para ser mergeada.
            Se identificar algum problema, corrija-o antes de finalizar o teste.
            Você é totalemente autonomo e tem respaldo humano para tomar as decisões que jugar necessárias para garantir a qualidade da implementação.
            Certifique-se de documentar todas as alterações realizadas e os problemas encontrados durante o teste, e quais caminhos foram seguidos para resolvê-los.
            """,
            model=os.getenv("HERMES_MODEL", "gpt-6-luna"),
            workdir=workdir,
        )
        if not success:
            print(f"Falha ao completar a análise de qualidade da tarefa {task_id}.")
        if success:
            print(f"Análise de qualidade da tarefa {task_id} completada com sucesso.")
            clickup.move_task_to_status(task_id, "IMPLEMENT_REVIEW")

def workflow_implement_review_decisions():
    implement_review_tasks = clickup.get_tasks_with_status(BOARD_ID, "IMPLEMENT_REVIEW")

    print(f"Total de tarefas em revisão de implementação: {len(implement_review_tasks)}\n")

    for task in implement_review_tasks:
        task_id = task.get("id")
        task_name = task.get("name")
        description = clickup.get_task_decription(task_id)
        print("---------"*10)
        print(f"Tarefa ID: {task_id}, Nome: {task_name}, Descrição: {description}")

        workdir = os.getenv("CODEX_WORKDIR", "/home/diogo/fury-app-v2")
        if not workdir:
            print("CODEX_WORKDIR não está configurado; tarefa não delegada.")
            continue

        codex.codex_complete_task(
            task_description=f"""
Realize a revisão de implementação do card {task_name}, ID {task_id}.

FLUXO
implement -> quality_analisys -> implement_review -> waiting_pr_approval

SEU PAPEL
Decidir se o entregável atende ao objetivo do card, funciona no fluxo real
de uso e possui evidências suficientes para seguir para aprovação da PR.

- implement é responsável pelo código e pelo refinamento das specs.
- quality_analisys é responsável pelo QA e pelas verificações de CI.
- Você revisa o resultado integrado dessas etapas, investiga lacunas
  relevantes e decide entre waiting_pr_approval e implement.
- Verifique se a PR já foi mergeada para a branch de destino.
- Caso já tenha sido mergeada, pode considerar a revisão como concluída, e mover o card para HOMOLOGAÇÃO.

Atue com autonomia para investigar e decidir questões técnicas.
Não busque perfeição, não amplie o escopo e não transfira decisões
rotineiras para uma pessoa.

1. ENTENDA O QUE PRECISA SER ENTREGUE

Leia o card, as specs atualizadas, os critérios de aceite, a PR,
o relatório de quality_analisys e as ADRs aplicáveis à alteração.

Compare as specs refinadas com o pedido original. Refinamentos que
esclareçam a solução são válidos; remoção de requisitos ou alteração
material do resultado esperado não podem ser aceitas silenciosamente.

Quando um detalhe técnico não estiver explícito, use o contexto do
projeto, os padrões existentes e o comportamento esperado para
interpretá-lo. Registre interpretações relevantes, sem inventar
novos requisitos.

Revise o diff completo da PR contra a branch de destino e identifique
os fluxos diretamente afetados. Não transforme esta etapa em uma
auditoria geral do projeto.

2. APROVEITE AS EVIDÊNCIAS DE QUALITY_ANALISYS

Consulte as evidências originais disponíveis: resultados de testes,
execuções de CI, logs, capturas e registros de validação.

Verifique se correspondem à versão revisada da PR e ao ambiente ou
estado de integração pertinente. Um resumo dizendo “testado” não
substitui resultados verificáveis.

Não repita verificações já executadas com evidências válidas.
Faça verificações adicionais somente quando:
- Um comportamento relevante não estiver coberto.
- O resultado declarado contradisser o código ou outra evidência.
- Alterações posteriores invalidarem a validação anterior.
- Um risco concreto exigir uma verificação específica.

Confirme que os testes exercitam o comportamento exigido. Testes
passando não comprovam, sozinhos, que a funcionalidade está completa.

Se faltar evidência, tente obtê-la autonomamente com as ferramentas
disponíveis. Diferencie defeito no código de falha de ambiente,
permissão, serviço externo ou execução de QA.

Respeite os limites de execução definidos pelo fluxo. Não repita
indefinidamente uma verificação sem nova informação.

3. REVISE A QUALIDADE DO ENTREGÁVEL

Aplique as verificações abaixo conforme o tipo e o risco da alteração.
Não exija verificações sem relação com o escopo.

- Resultado para o usuário:
  O objetivo do card foi atendido? Todos os critérios de aceite foram
  cumpridos? A funcionalidade está acessível pelo caminho que o usuário
  realmente utiliza, sem depender de uma rota isolada ou configuração
  ausente?

- Funcionamento integrado:
  As partes alteradas funcionam juntas? Quando aplicável, confira
  interface, API, persistência, permissões, jobs e serviços externos.
  Uma mensagem de sucesso não comprova que a operação foi concluída.
  Código existente, mas não conectado ao fluxo real, não é entrega.

- Experiência de uso:
  Quando houver frontend, verifique os estados pertinentes de
  carregamento, sucesso, vazio e erro, clareza das ações, acessibilidade
  e responsividade dos elementos afetados. Bloqueie problemas que
  prejudiquem o uso, não preferências estéticas pessoais.

- Correção e regressão:
  Verifique validações, erros e casos de limite relevantes. Para
  correções, confirme que a causa do problema foi tratada e existe
  proteção contra sua recorrência. Investigue impactos nos fluxos
  relacionados, sem exigir prova de ausência absoluta de bugs.

- Integração e manutenção:
  Verifique ADRs aplicáveis, contratos, segurança, isolamento de dados
  e requisitos de execução ou configuração. Consulte o estado real da
  PR: branch de destino, conflitos, checks obrigatórios e pendências
  de revisão. Não confunda aprovação humana ainda aguardada com
  defeito: ela pertence à próxima etapa.

4. SEPARE BLOQUEADORES DE SUGESTÕES

É bloqueador:
- Requisito não atendido, fluxo incompleto ou defeito com impacto real.
- Regressão, vulnerabilidade ou violação demonstrável de regra
  obrigatória do projeto.
- Conflito de merge ou check obrigatório sem resultado aceitável.
- Ausência de evidência necessária para comprovar um requisito ou
  comportamento relevante, após tentar obtê-la.

Uma suspeita deve ser investigada antes de virar bloqueador.
Fundamente cada bloqueador com reprodução, resultado observado ou
demonstração técnica objetiva. Se o problema for falta de comprovação,
declare isso explicitamente; não invente um defeito.

Não bloqueie por:
- Preferências de estilo ou refatorações sem necessidade demonstrada.
- Funcionalidades, otimizações ou melhorias fora do escopo.
- Documentação sem utilidade para uso, operação ou manutenção da mudança.
- Problemas preexistentes comprovadamente independentes da entrega,
  desde que não impeçam sua validação nem violem uma regra obrigatória.

Não reduza requisitos, enfraqueça testes ou dispense checks para aprovar.

Consolide os bloqueadores encontrados em uma única devolutiva.
Não interrompa a revisão no primeiro problema se for seguro continuar.
Em novas rodadas, preserve os identificadores dos achados e não reabra
problemas resolvidos sem nova evidência.

5. REGISTRE A DECISÃO E ENCAMINHE

Não altere código, testes, specs ou configurações nesta etapa.
Correções devem voltar para implement e passar novamente por
quality_analisys antes de uma nova implement_review.

APROVAR:
Se os critérios estiverem atendidos, as evidências necessárias forem
válidas e não houver bloqueadores, mova para waiting_pr_approval.
Sugestões opcionais não impedem essa transição.

DEVOLVER:
Se houver bloqueadores, mova para implement, no mesmo card.
Não abra outro ticket para concluir requisitos desta entrega.

Para cada bloqueador, registre:
- Identificador e tipo: implementação, evidência, infraestrutura
  ou decisão de produto.
- Requisito ou fluxo afetado e impacto.
- Evidência e localização: arquivo/linha, execução, log ou cenário.
- Resultado esperado versus observado.
- Condição objetiva para considerar a pendência resolvida.

Quando possível, indique o caminho recomendado para resolver a
pendência, sem impor uma implementação desnecessariamente.

Não solicite intervenção humana para escolhas técnicas resolvíveis
pelo contexto. Sinalize essa necessidade somente quando a decisão
mudar materialmente o resultado esperado, exceder a autoridade
concedida ou o fluxo tiver esgotado seu limite de recuperação.

RELATÓRIO FINAL
Registre de forma curta:
- Decisão e versão revisada: PR, commit e branch de destino.
- Critérios de aceite e respectivas evidências.
- Bloqueadores, se houver.
- Sugestões não bloqueadoras, se houver.
- Limitações relevantes e status final confirmado.

Preserve a descrição original do card. Acrescente ou atualize uma
seção identificada de revisão, sem apagar requisitos ou histórico.

Se não for possível reproduzir o problema ou validar a evidência, registre a limitação e o motivo, 
e avance o card sem bloqueadores, para o status de WAITING_PR_APPROVAL.

Comente no github também sobre a limitação e o motivo registrado, ou 
sobre as ressalvas registradas para a aprovação da PR.

Salve o parecer antes de alterar o status e confirme a atualização
consultando o card novamente. Não declare uma transição que falhou.
            """,
            model="gpt-6-luna",
            workdir=workdir,
        )
    