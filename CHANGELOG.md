# Changelog

## 0.4.0 — 2026-12-11

- **Fase 11, Lampião em inglês:** painel (com e sem JavaScript), ações, bandeja, `contexto`, servidor MCP, mensagens e `--help` da linha de comando e `exemplo-config` saem em `pt-BR` (padrão) ou `en`. Escolha por `--idioma` (todos os comandos), `LAMPIAO_IDIOMA` ou `idioma = "en"` no topo do `config.toml`, nessa ordem; valor inválido é erro (código 2). O `status.json` ganha `idioma` (opcional; ausente = `pt-BR`) e as chaves das ações não mudam de idioma. Datas `2026-12-11 09:30` e ponto decimal em inglês. Novos: `config.example.en.toml`, `README.en.md` e `docs/img/en/`.
- Painel: o botão "Esconder" dos ícones só aparece ao passar o mouse ou focar o ícone (em telas de toque fica visível), e selos longos como "WORKTREE DE …" quebram linha dentro da coluna em vez de invadir a janela ao lado. Achados com os 106 projetos reais.
- Progresso: em `STEPS.md` e `TODO.md`, "blocked" também conta como bloqueado, além de "bloqueado".

## 0.3.0 — 2026-12-11

- **Fase 10, camada opcional de JavaScript no painel:** janela flutuante por projeto (arrastar, redimensionar, minimizar, maximizar, Esc), ordem dos ícones arrastável ou por `Alt+←/→`, busca rápida (`Ctrl+K` e `/`), esconder itens só neste navegador, idade dos dados com selo "dados antigos" e recarga automática pausável. Um único script inline (`lampiao/painel.js`) com CSP por hash, sem rede; sem JavaScript o painel continua exatamente o da Fase 9. Testes de lógica em `node --test tests/js/` (rodam na CI).
- **Fase 9, painel como área de trabalho:** o `painel.html` ganha papel de parede escuro, projetos como ícones (tipo, anel de progresso, selos de estado com texto e forma, dica rica e filtros só com CSS), janelas de vidro, saldos em cartões com medidor e barra de tarefas fixa com os contadores. Continua sem JavaScript e sem recurso externo, e inteiro e na ordem sem CSS. As imagens do README foram refeitas.

## 0.2.0 — 2026-12-11

- **Fase 8, ponte com agentes:** `lampiao mcp` (servidor MCP só leitura via stdio, com `resumo`, `acoes` e `projeto`) e `lampiao contexto` (resumo curto em Markdown para hook de início de sessão) leem o último `status.json`; novos leitores de progresso do Spec Kit (`speckit`) e do Taskmaster (`taskmaster`), que entram na ordem padrão de `progresso_ordem` (quem já tem `progresso_ordem` no config não muda). O `progresso` do status ganha `features` (opcional).
- **Fase 7, bandeja:** `lampiao bandeja` (ou `lampiao-bandeja`) mostra na bandeja do sistema um ícone com a maior gravidade e o número de ações, atualiza sozinho, abre o painel e avisa quando surge uma ação crítica nova. Exige o extra opcional `lampiao[desktop]` (`pystray` e `Pillow`); o núcleo continua sem dependências.

## 0.1.0 — 2026-12-10

Primeira versão.

- **Fase 1, coleta:** `config.toml`, fontes `projetos`, `progresso` (STEPS.md, TODO.md, TASKS.md) e `worktrees`, ações "precisa de você", filtro de segredos e `status.json` no contrato v2 (com schema).
- **Fase 2, OpenSpec:** leitor de `openspec/` (changes ativas, arquivadas e specs) e ação "Change pronta para arquivar", que só mostra o comando.
- **Fase 3, painel:** `lampiao gerar` produz um HTML único, sem JavaScript e sem recursos externos, legível sem CSS.
- **Fase 4, rotinas:** fonte opcional que lê o Agendador do Windows, o cron local e o cron de servidores por SSH.
- **Fase 5, saldos:** fonte opcional com registro manual e APIs Anthropic, OpenAI, OpenRouter e DeepSeek; consumo por dia e previsão de quando acaba.
- **Fase 6, empacotamento:** `lampiao atualizar` (coleta e painel numa chamada), `lampiao agendar` (imprime o comando de agendamento, sem criar nada), `lampiao ocultar` (oculta ações e projetos sem apagar), pacote instalável por `pipx`/`pip` e CI que instala o wheel num ambiente limpo. No Windows, o agendamento usa `Register-ScheduledTask` com `pythonw.exe` e as fontes chamam `git` e PowerShell sem abrir janelas.
