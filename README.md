# Lampião

Painel local que observa vários projetos trabalhados com agentes de IA e mostra **o que precisa de você**: progresso, trabalho de agentes não salvo, rotinas que falharam e consumo de créditos. Funciona com qualquer método (`STEPS.md`, OpenSpec, lista de tarefas) e **nunca executa nada**: só lê e sugere.

> Em construção. A coleta (Fases 1 e 2) grava o `status.json` e o painel HTML estático (Fase 3) já é gerado a partir dele. As rotinas (Fase 4) já são lidas; os saldos vêm depois. Veja `STEPS.md`.

## Uso

```
python -m pip install -e .
mkdir -p ~/.config/lampiao
lampiao exemplo-config > ~/.config/lampiao/config.toml   # edite: raizes = ["~/projetos"]
lampiao coletar                                          # grava status.json na pasta atual
lampiao gerar                                            # lê status.json e grava painel.html
```

`lampiao coletar --config caminho.toml --saida status.json` escolhe a configuração e o arquivo de saída (também vale a variável `LAMPIAO_CONFIG`). O progresso vem, em ordem, de `openspec/` (changes ativas, arquivadas e specs), `STEPS.md`, `TODO.md` ou `TASKS.md`: vale a primeira fonte que existir na pasta do projeto, e a ordem se muda em `progresso_ordem` no config. Uma change do OpenSpec com todas as tarefas feitas vira a ação "Change pronta para arquivar", que só mostra o comando `openspec archive`. `lampiao gerar --status status.json --saida painel.html` gera o painel (HTML único, sem JavaScript e sem recursos externos). Códigos de saída: 0 ok, 2 erro de configuração, 3 a verificação de segredos barrou a gravação, 4 status ausente, inválido ou fora do contrato v2. O Lampião só lê e sugere comandos; nunca os executa.

### Rotinas (opcional)

A fonte `rotinas` não vem ligada: acrescente-a a `fontes` no config (`fontes = ["projetos", "progresso", "worktrees", "rotinas"]`). No Windows lê o Agendador de Tarefas (fora de `\Microsoft\`); no Linux e no macOS lê `crontab -l`. O cron não registra resultado, então só o Windows aponta falha. Para servidores remotos, descreva cada um (o Lampião roda um único `crontab -l` por servidor e por coleta, com `BatchMode=yes`: precisa de chave SSH já configurada e nunca pede senha). O painel mostra só o `nome`, nunca o `destino`:

```
[rotinas]
locais = true          # rotinas desta máquina
filtro = ["backup"]    # opcional: só rotinas cujo nome ou comando contenha um destes textos

[[rotinas.ssh]]
nome = "servidor-a"
destino = "usuario@servidor-a.exemplo"
```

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
