# STEPS — Lampião

## Fase 0 — Esqueleto (concluída)
- [x] Repositório novo, sem histórico de outro projeto
- [x] Licença MIT, README, REQUIREMENTS, ARCHITECTURE, STEPS
- [x] `pyproject.toml`, pacote mínimo, `lampiao --version`, teste
- [x] CI (pytest + ruff) em Ubuntu, Windows e macOS
- [x] CI verde no GitHub: 6 de 6 (Ubuntu, Windows, macOS × Python 3.11 e 3.13)

## Fase 1 — Núcleo de coleta (concluída)
- [x] `config.toml` e exemplo comentado
- [x] Fontes `projetos`, `progresso` (STEPS, TODO), `worktrees`
- [x] `acoes.derivar`, `sanear`, contrato v2 com schema
- [x] Projetos de exemplo gerados pelos testes
- [x] Teste de segredos

## Fase 2 — Leitor OpenSpec (concluída)
- [x] Leitor `openspec` (changes ativas, arquivadas, specs) em `progresso_ordem`, com precedência padrão
- [x] Ação "Change pronta para arquivar" (só exibe `openspec archive`)
- [x] Schema com `changes_ativas`, `changes_arquivadas` e `specs`
- [x] Testes com projeto fictício e documentação

## Fase 3 — Painel HTML estático (prova sem JS e sem CSS)
- [x] `textos.py` com os textos visíveis do painel
- [x] `painel.gerar` (função pura, tudo escapado, sem `<script>`, sem recursos externos) e `painel.gravar` (atômico)
- [x] Comando `lampiao gerar [--status] [--saida]` (verifica segredos; códigos 3 e 4)
- [x] Testes: estrutura, hierarquia de títulos, leitura sem CSS, escape, status vazio, sem recursos externos, CLI
- [ ] Prova manual sem JS e sem CSS no navegador
## Fase 4 — Rotinas (cron, Agendador do Windows, SSH)
## Fase 5 — Saldos
## Fase 6 — Empacotamento e documentação
## Fase 7 (opcional) — App de desktop
## Fase 8 (opcional) — Ponte com métodos de agente

## Registro
- 2026-12-10: Fase 0 criada e publicada em github.com/estudio-max/lampiao (público); primeira CI verde.
- 2026-12-10: Fase 1 implementada (config, fontes projetos/progresso/worktrees, ações, sanear, contrato v2 com schema, CLI `coletar`); 82 testes passando, ruff limpo.
- 2026-12-10: Fase 2 implementada (leitor OpenSpec, ação de arquivar, schema); 84 testes passando, ruff limpo.
- 2026-12-10: Fase 3 implementada (`painel.py`, `textos.py`, `lampiao gerar`); 92 testes passando, ruff limpo; falta a prova manual sem JS e sem CSS.
