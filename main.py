import time
from src.workflow_code import execute_workflow_clickup_tickets, workflow_implementation_decisions, workflow_triagem_decisions, workflow_quality_analysis_decisions, workflow_implement_review_decisions

def main():
    try:
        while True:
            workflow_triagem_decisions()
            workflow_implementation_decisions()
            workflow_quality_analysis_decisions()
            workflow_implement_review_decisions()
            time.sleep(60*10)
    except KeyboardInterrupt:
        print("Encerrando o workflow.")
    except Exception as e:
        print(f"Erro inesperado: {e}")


if __name__ == "__main__":
    main()