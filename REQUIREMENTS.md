# REQUIREMENTS — Lampião

## Para quem
Quem mantém vários projetos ao mesmo tempo com agentes de IA (Claude Code, Codex e outros) e quer, numa só tela, saber o que precisa da sua atenção.

## O que faz
Coleta o estado de projetos locais e gera um painel. Não coordena agentes nem executa correções.

Status: **implementado**, **parcial**, **pendente**, **fora de escopo**.

### Requisitos funcionais
| ID | Requisito | Prioridade | Status |
|---|---|---|---|
| RF1 | Ler a configuração do usuário (`config.toml`): raízes de projetos, fontes ligadas, provedores, limiares, ocultos | Alta | pendente |
| RF2 | Inventariar projetos nas raízes: git (branch, sujo, à frente), descrição, atividade | Alta | pendente |
| RF3 | Ler progresso de `STEPS.md`, `TODO.md`/`TASKS.md` e OpenSpec (`openspec/changes/*/tasks.md`), informando a fonte | Alta | pendente |
| RF4 | Auditar worktrees: trabalho não salvo, commits só locais, mesclada, enviada e não mesclada | Alta | pendente |
| RF5 | Ler rotinas: cron local, Agendador do Windows, cron remoto por SSH (um comando por coleta) | Média | pendente |
| RF6 | Ler saldos/gasto de provedores por API ou registro manual, com consumo e previsão | Média | pendente |
| RF7 | Derivar ações ("precisa de você") com gravidade e "o que fazer" | Alta | pendente |
| RF8 | Gerar `status.json` (contrato v2, com schema) e `painel.html` estático | Alta | pendente |
| RF9 | Ocultar projeto/alerta sem apagar (`lampiao ocultar <id>`) | Média | pendente |
| RF10 | `lampiao agendar` imprime o comando para cron/launchd/Agendador, sem criar nada sozinho | Baixa | pendente |
| RF11 | `lampiao --version` | Alta | implementado |

### Requisitos não funcionais
| ID | Requisito | Status |
|---|---|---|
| RNF1 | Núcleo só com a biblioteca padrão do Python (3.11+) | implementado |
| RNF2 | Nunca executa comandos sugeridos; só exibe | pendente (vale desde a Fase 1) |
| RNF3 | Uma fonte com falha não derruba a coleta; vira erro visível daquela fonte | pendente |
| RNF4 | Segredos só em variável de ambiente ou arquivo do usuário fora do repositório; filtro de saída provado por teste | pendente |
| RNF5 | Painel acessível: conteúdo inteiro no HTML, legível sem JS e sem CSS, estado nunca só por cor, teclado | pendente |
| RNF6 | Funciona em Linux, Windows e macOS (CI nos três) | implementado (CI verde nos três) |
| RNF7 | Textos em português primeiro, reunidos num único módulo | pendente |

## Fora de escopo
- Executar, disparar ou orquestrar agentes.
- Servidor obrigatório: o painel é um arquivo local; publicar é opcional (exemplo em script).

## Dúvidas e decisões pendentes
- Nenhuma bloqueando a Fase 1.
