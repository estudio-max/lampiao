# Changelog

## Não lançado

- **Fase 7, bandeja:** `lampiao bandeja` (ou `lampiao-bandeja`) mostra na bandeja do sistema um ícone com a maior gravidade e o número de ações, atualiza sozinho, abre o painel e avisa quando surge uma ação crítica nova. Exige o extra opcional `lampiao[desktop]` (`pystray` e `Pillow`); o núcleo continua sem dependências.

## 0.1.0 — 2026-12-10

Primeira versão.

- **Fase 1, coleta:** `config.toml`, fontes `projetos`, `progresso` (STEPS.md, TODO.md, TASKS.md) e `worktrees`, ações "precisa de você", filtro de segredos e `status.json` no contrato v2 (com schema).
- **Fase 2, OpenSpec:** leitor de `openspec/` (changes ativas, arquivadas e specs) e ação "Change pronta para arquivar", que só mostra o comando.
- **Fase 3, painel:** `lampiao gerar` produz um HTML único, sem JavaScript e sem recursos externos, legível sem CSS.
- **Fase 4, rotinas:** fonte opcional que lê o Agendador do Windows, o cron local e o cron de servidores por SSH.
- **Fase 5, saldos:** fonte opcional com registro manual e APIs Anthropic, OpenAI, OpenRouter e DeepSeek; consumo por dia e previsão de quando acaba.
- **Fase 6, empacotamento:** `lampiao atualizar` (coleta e painel numa chamada), `lampiao agendar` (imprime o comando de agendamento, sem criar nada), `lampiao ocultar` (oculta ações e projetos sem apagar), pacote instalável por `pipx`/`pip` e CI que instala o wheel num ambiente limpo. No Windows, o agendamento usa `Register-ScheduledTask` com `pythonw.exe` e as fontes chamam `git` e PowerShell sem abrir janelas.
