# Lampião

Painel local que observa vários projetos trabalhados com agentes de IA e mostra **o que precisa de você**: progresso, trabalho de agentes não salvo, rotinas que falharam e consumo de créditos. Funciona com qualquer método (`STEPS.md`, OpenSpec, lista de tarefas) e **nunca executa nada**: só lê e sugere.

> Em construção (Fase 0: esqueleto). Ainda não há coleta nem painel. Veja `STEPS.md`.

## Desenvolvimento

Requer Python 3.11 ou mais recente.

```
python -m pip install -e . pytest ruff
python -m pytest -q
python -m ruff check .
python -m lampiao --version
```

Documentação: `REQUIREMENTS.md` (o que faz), `ARCHITECTURE.md` (como é feito), `STEPS.md` (em que ponto está).

## Licença

MIT.
