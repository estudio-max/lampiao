# REQUIREMENTS — Lampião

## Para quem
Quem mantém vários projetos ao mesmo tempo com agentes de IA (Claude Code, Codex e outros) e quer, numa só tela, saber o que precisa da sua atenção.

## O que faz
Coleta o estado de projetos locais e gera um painel. Não coordena agentes nem executa correções.

Status: **implementado**, **parcial**, **pendente**, **fora de escopo**.

### Requisitos funcionais
| ID | Requisito | Prioridade | Status |
|---|---|---|---|
| RF1 | Ler a configuração do usuário (`config.toml`): raízes de projetos, fontes ligadas, provedores, limiares, ocultos | Alta | implementado |
| RF2 | Inventariar projetos nas raízes: git (branch, sujo, à frente), descrição, atividade | Alta | implementado |
| RF3 | Ler progresso de `STEPS.md`, `TODO.md`/`TASKS.md`, OpenSpec (`openspec/changes/*/tasks.md`), Spec Kit (`specs/*/tasks.md`) e Taskmaster (`.taskmaster/tasks/tasks.json`), informando a fonte | Alta | implementado (STEPS, TODO/TASKS, OpenSpec, Spec Kit e Taskmaster) |
| RF4 | Auditar worktrees: trabalho não salvo, commits só locais, mesclada, enviada e não mesclada | Alta | implementado |
| RF5 | Ler rotinas: cron local, Agendador do Windows, cron remoto por SSH (um comando por coleta) | Média | implementado (cron não registra resultado: só o Windows aponta falha) |
| RF6 | Ler saldos/gasto de provedores por API ou registro manual, com consumo e previsão | Média | implementado (as APIs da Anthropic e da OpenAI dão o gasto dos últimos 30 dias, não o saldo; OpenRouter e DeepSeek dão o saldo; APIs testadas só com respostas de exemplo) |
| RF7 | Derivar ações ("precisa de você") com gravidade e "o que fazer" | Alta | implementado |
| RF8 | Gerar `status.json` (contrato v2, com schema) e `painel.html` estático | Alta | implementado |
| RF9 | Ocultar projeto/alerta sem apagar (`lampiao ocultar <item>`; item = chave da ação ou id do projeto) | Média | implementado |
| RF10 | `lampiao agendar` imprime o comando para cron/launchd/Agendador, sem criar nada sozinho | Baixa | implementado (PowerShell `Register-ScheduledTask` no Windows, crontab nos demais, inclusive macOS) |
| RF11 | `lampiao --version` | Alta | implementado |
| RF12 | Servidor MCP só leitura via stdio (`lampiao mcp`) com `resumo`, `acoes` e `projeto`, lendo o último `status.json` | Média | implementado (provado com subprocesso e JSON-RPC à mão; ainda sem cliente MCP real) |
| RF13 | `lampiao contexto [projeto]`: resumo curto em Markdown do último status, para hook de início de sessão de agente (nunca falha, nunca coleta) | Média | implementado |
| RF14 | Visual de área de trabalho: papel de parede escuro, projetos como ícones (tipo, anel de progresso, selo e forma de estado, linha de estado em texto), janelas de vidro, barra de tarefas fixa com contadores, dica e filtros só com CSS; sem recurso externo (a camada de JavaScript é opcional: RF15), conteúdo inteiro e na ordem sem CSS, contraste ≥ 4,5:1, foco visível, uma coluna abaixo de 1100 px, movimento desligado com `prefers-reduced-motion` | Média | implementado |
| RF15 | Camada opcional de JavaScript no painel (melhoria progressiva): sem JS o painel é o do RF14. Com JS: janela flutuante do projeto (arrastar, redimensionar, minimizar para a barra, maximizar, Esc), ordem dos ícones arrastável ou por `Alt+←/→` com anúncio, busca rápida (`Ctrl+K` e `/`), esconder itens só neste navegador (`localStorage`, com o comando permanente à vista), idade dos dados e selo de dados antigos, recarga automática pausável. Um único `<script>` inline (`lampiao/painel.js`) com CSP por hash e sem `connect-src`; sem `innerHTML`, `eval`, `fetch` e afins; o conteúdo nunca nasce do JS; CSS que só serve ao JS fica atrás de `html.js`; `prefers-reduced-motion` respeitado; tudo por teclado | Média | implementado |
| RF16 | Idioma: tudo o que o usuário lê (painel com e sem JS, ações, bandeja, `contexto`, servidor MCP, mensagens e `--help` da CLI, `exemplo-config`) sai em `pt-BR` (padrão) ou `en`. Escolha: `--idioma` > `LAMPIAO_IDIOMA` > `idioma` no `config.toml` > `pt-BR`, sem detectar o sistema; valor inválido = erro, código 2. O `status.json` guarda `idioma`; as ações nascem na coleta já no idioma escolhido e suas chaves (`lampiao ocultar`) não mudam entre idiomas; `gerar` usa o idioma do status, salvo `--idioma`. Datas `AAAA-MM-DD` e ponto decimal em inglês | Média | implementado |

### Requisitos não funcionais
| ID | Requisito | Status |
|---|---|---|
| RNF1 | Núcleo só com a biblioteca padrão do Python (3.11+) | implementado |
| RNF2 | Nunca executa comandos sugeridos; só exibe | implementado |
| RNF3 | Uma fonte com falha não derruba a coleta; vira erro visível daquela fonte | implementado |
| RNF4 | Segredos só em variável de ambiente ou arquivo do usuário fora do repositório; filtro de saída provado por teste | implementado |
| RNF5 | Painel acessível: conteúdo inteiro no HTML, legível sem JS e sem CSS, estado nunca só por cor, teclado | implementado (provado no navegador) |
| RNF6 | Funciona em Linux, Windows e macOS (CI nos três) | implementado (CI verde nos três) |
| RNF7 | Textos em português primeiro, reunidos num único módulo (`textos.py`), com tradução em `textos_en.py` de mesmas chaves | implementado (RF16) |

## Fora de escopo
- Executar, disparar ou orquestrar agentes.
- Servidor obrigatório: o painel é um arquivo local; publicar é opcional (exemplo em script).

## Dúvidas e decisões pendentes
- Nenhuma bloqueando a Fase 1.
