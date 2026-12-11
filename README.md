# Lampião

Painel local que observa vários projetos trabalhados com agentes de IA e mostra **o que precisa de você**: progresso, trabalho de agentes não salvo, rotinas que falharam e consumo de créditos. Funciona com qualquer método (`STEPS.md`, OpenSpec, lista de tarefas) e **nunca executa nada**: só lê e sugere.

> Em construção. A coleta (Fase 1) já funciona e grava um `status.json`; o **painel HTML vem na Fase 3**. Veja `STEPS.md`.

## Uso

```
python -m pip install -e .
mkdir -p ~/.config/lampiao
lampiao exemplo-config > ~/.config/lampiao/config.toml   # edite: raizes = ["~/projetos"]
lampiao coletar                                          # grava status.json na pasta atual
```

`lampiao coletar --config caminho.toml --saida status.json` escolhe a configuração e o arquivo de saída (também vale a variável `LAMPIAO_CONFIG`). Códigos de saída: 0 ok, 2 erro de configuração, 3 a verificação de segredos barrou a gravação. O Lampião só lê e sugere comandos; nunca os executa.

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
