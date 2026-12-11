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

## Fase 3 — Painel HTML estático (concluída)
- [x] `textos.py` com os textos visíveis do painel
- [x] `painel.gerar` (função pura, tudo escapado, sem `<script>`, sem recursos externos) e `painel.gravar` (atômico)
- [x] Comando `lampiao gerar [--status] [--saida]` (verifica segredos; códigos 3 e 4)
- [x] Testes: estrutura, hierarquia de títulos, leitura sem CSS, escape, status vazio, sem recursos externos, CLI
- [x] Prova manual no navegador: com CSS, sem CSS e sem JS (105 projetos reais), teclado e contraste AA medido
## Fase 4 — Rotinas (cron, Agendador do Windows, SSH) (concluída)
- [x] Config `[rotinas]` (`locais`, `filtro`, `[[rotinas.ssh]]`), fonte `rotinas` opt-in
- [x] Fonte `rotinas.py`: Agendador do Windows (PowerShell), `crontab -l` local e por SSH (BatchMode, um por servidor), runner injetável
- [x] Schema com `rotinas` opcional, ações "Rotina falhou" e "Rotinas indisponíveis", seção Rotinas no painel
- [x] Testes com amostras e runner falso (sem tocar no Agendador nem em SSH)
- [x] Prova com o Agendador real desta máquina (36 tarefas em 3,5 s; com filtro, 6 rotinas próprias e a falha real apontada); painel conferido com e sem CSS
## Fase 5 — Saldos (RF6) (concluída)
- [x] Config `[saldos]` (`alerta_dias`, `registro`, `[[saldos.api]]` com `chave_env` = nome da variável, nunca a chave); fonte `saldos` opt-in
- [x] Registro manual em TOML (consumo entre anotações, recarga, previsão) com validação clara
- [x] APIs Anthropic (admin), OpenAI (admin), OpenRouter e DeepSeek com `buscar` injetável, paginação e erro isolado por conta
- [x] Chave só em `os.environ` na hora da requisição; erros saneados; teste de que a chave falsa não aparece no status nem no HTML
- [x] Schema com `saldos` opcional, ações (esgotado, acaba em N dias, aviso, indisponível) e seção Saldos no painel
- [x] Testes sem rede (socket bloqueado em todos os testes)
- [x] Prova real com registro manual (consumo e previsão conferidos à mão; conta de API sem variável vira aviso claro); painel com e sem CSS
## Fase 6 — Empacotamento e documentação (concluída)
- [x] `lampiao atualizar` (coleta e painel numa chamada; `config.caminho` público)
- [x] `lampiao agendar` (só imprime: PowerShell `Register-ScheduledTask` no Windows, crontab nos demais; intervalo de 5 a 1440 min)
- [x] `lampiao ocultar` (RF9): `ocultos.txt`, efeito em `coleta.montar`, painel e schema
- [x] Pacote 0.1.0: `pyproject.toml` completo, `CHANGELOG.md`, wheel com `config.exemplo.toml` e `schema/*.json` conferido
- [x] CI: job `pacote` (wheel, venv limpo, `lampiao atualizar`) no Ubuntu e no Windows
- [x] README reescrito como guia de uso
- [x] Prova de instalação limpa local (wheel em venv novo: `--version`, `exemplo-config`, `atualizar`, `ocultar`; `atualizar` via `pythonw` sem console em 44 s)
- [x] CI verde com o job `pacote` (Ubuntu e Windows: wheel instalado em venv limpo, versão 0.1.0 e painel gerado)
## Fase 7 — App de desktop: ícone na bandeja (concluída)
- [x] Extra `desktop` (`pystray`, `Pillow`) e `lampiao-bandeja` (gui-script); núcleo segue sem dependências
- [x] `lampiao/bandeja.py`: `resumo`, `novas_criticas`, `desenhar` (puras) e `rodar` (menu, thread de atualização, notificação de crítica nova)
- [x] `lampiao bandeja` e `atualizar()` reutilizável sem imprimir (o CLI `atualizar` não mudou)
- [x] Testes sem `pystray` (nunca importado); CI instala `Pillow` só para o desenho
- [x] README, ARCHITECTURE e CHANGELOG
- [x] Prova no Windows com o ícone real (pystray: dica e imagem após a coleta, "Atualizar agora" desabilitado durante a coleta, "Sair"; `lampiao-bandeja.exe` sobe por `pythonw` sem console)
## Fase 8 — Ponte com métodos de agente (concluída)
- [x] Leitores de progresso `speckit` (`.specify/` mais `specs/*/tasks.md`, com `features`) e `taskmaster` (`tasks.json` com e sem etiquetas); `progresso_ordem` padrão, exemplo de config, schema e painel
- [x] `lampiao contexto [projeto] [--config] [--status] [--max]`: Markdown curto do último status, sempre código 0
- [x] `lampiao mcp [--config] [--status]`: servidor MCP só leitura via stdio (`resumo`, `acoes`, `projeto`)
- [x] Testes: leitores, contexto, despacho e subprocesso via stdio (sem rede)
- [x] README (seção "Para agentes"), REQUIREMENTS (RF3, RF12, RF13), ARCHITECTURE e CHANGELOG
- [x] Prova com cliente MCP real (SDK oficial `mcp` 2.3.0: negociou 2025-11-25, listou as 3 ferramentas só leitura, chamou cada uma e os erros de argumento); `lampiao contexto` com o status real
- [ ] Prova dentro do Claude Code (`claude mcp add`) e com o hook `SessionStart` real: fica para o usuário, porque mexe na configuração dele

## Fase 9 — Painel com visual de área de trabalho (concluída)
- [x] Papel de parede escuro, barra de tarefas fixa (h1, nav, contadores com forma e texto), janelas de vidro e cartões de ação
- [x] Mesa de ícones por projeto: glifo por tipo (pasta sem git), anel de progresso (`--p`), anel tracejado sem arquivo de progresso, bolinha com a forma da pior gravidade, linha de estado em texto (ERRO, PENDÊNCIA, GIT SUJO n, INATIVO, SEM GIT, OK), engrenagem de CI, fita CÓPIA, ponto de calor, INATIVO dessaturado
- [x] Ordem: com problema, atividade mais recente, nome, cópias por último (tabela de detalhes na mesma ordem)
- [x] Dica rica em `:hover`/`:focus-within` e filtros por radios com `:has()`, sem JS
- [x] Saldos em cartões com medidor semicircular (`--d`); rotinas que falharam com selo ERRO
- [x] Testes novos em `tests/test_painel.py` e `tests/test_saldos.py`; imagens `capa`, `projetos`, `saldos`, `sem-css` e `bandeja` refeitas
- [ ] Prova com o teclado e com JS/CSS desligados em navegador de verdade: ver o registro

## Fase 10 — Camada opcional de JavaScript no painel (concluída)
- [x] `lampiao/painel.js` (um script inline, CSP por hash, sem `connect-src`), textos em `textos.JS` num bloco JSON escapado; `gerar(status, js=True)`
- [x] Janela do projeto, ordem arrastável (e `Alt+←/→` com anúncio), busca rápida, esconder neste navegador, idade dos dados, recarga automática pausável, animação leve
- [x] Testes: `tests/test_painel_js.py` (hash da CSP, sem JS igual à Fase 9, escape do JSON, APIs proibidas, CSS atrás de `html.js`) e `tests/js/` com `node --test` (lógica pura); CI com `node --check` e `node --test`
- [x] `janela.png` no demo (`?abrir=<id>`)
- [ ] Prova com leitor de tela, Firefox, Safari e toque

## Fase 11 — Lampião em inglês (concluída)
- [x] `textos_en.py` com as mesmas chaves de `textos.py`; `textos.usar(idioma)`; `lampiao/idioma.py` (`--idioma` > `LAMPIAO_IDIOMA` > `idioma` do config > `pt-BR`); o `--help` sai no idioma escolhido
- [x] Textos fixos movidos para `textos.py`: ações, mensagens das fontes, erros de config, CLI, bandeja, contexto, MCP e agendar; formatos de data e número por idioma; `<html lang>`
- [x] `status.json` com `idioma` (schema); `gerar` usa o do status, salvo `--idioma`; chaves de ação iguais nos dois idiomas
- [x] `config.example.en.toml` (empacotado), `README.en.md`, `gerar_demo.py --idioma en` e imagens em `docs/img/en/`
- [x] `tests/test_idioma.py`: paridade de chaves e campos, painel/JSON/contexto/MCP/CLI sem palavras em português, precedência, valor inválido, chaves de ação, datas e números
- [ ] Prova com leitor de tela e revisão do inglês por um falante nativo

## Registro
- 2026-12-10: Fase 0 criada e publicada em github.com/estudio-max/lampiao (público); primeira CI verde.
- 2026-12-10: Fase 1 implementada (config, fontes projetos/progresso/worktrees, ações, sanear, contrato v2 com schema, CLI `coletar`); 82 testes passando, ruff limpo.
- 2026-12-10: Fase 2 implementada (leitor OpenSpec, ação de arquivar, schema); 84 testes passando, ruff limpo.
- 2026-12-10: Fase 3 implementada (`painel.py`, `textos.py`, `lampiao gerar`); 92 testes passando, ruff limpo.
- 2026-12-10: Prova manual da Fase 3 com os projetos reais: conteúdo completo e na ordem sem CSS (o painel não tem JS), foco visível, contraste ≥ 6,7:1. Corrigidos o selo colado no título sem CSS, `gerar` com status incompleto (código 4) e a data da última atividade.
- 2026-12-10: Fase 3 publicada; CI verde 6 de 6 (Ubuntu, Windows, macOS × Python 3.11 e 3.13).
- 2026-12-10: Fase 4 implementada (fonte `rotinas`: Agendador do Windows, cron local e por SSH; ações e painel); 128 testes passando, ruff limpo.
- 2026-12-10: Prova da Fase 4 no Agendador real: sem filtro, falhas de atualizadores de terceiros viram ruído, então o exemplo de config passa a recomendar `filtro`; texto do detalhe ("terminou com o código 0x1") e legenda local corrigidos. cron por SSH só testado com runner falso.
- 2026-12-10: Fase 5 implementada (fonte `saldos`: registro manual e APIs Anthropic, OpenAI, OpenRouter e DeepSeek; previsão, ações e painel); 196 testes passando, ruff limpo. As APIs foram testadas só com respostas de exemplo da documentação, sem chamar os provedores de verdade; a Anthropic e a OpenAI informam gasto, não saldo.
- 2026-12-10: Prova da Fase 5 de ponta a ponta com registro manual; corrigida a linha de conta com erro, que tinha uma célula a mais (teste agora compara células com colunas). APIs reais não verificadas: não há chaves nesta máquina.
- 2026-12-10: Fase 6 implementada (`atualizar`, `agendar`, `ocultar`, pacote 0.1.0, job `pacote` na CI, guia de uso); testes e ruff limpos. Prova de instalação limpa e CI do job `pacote` ainda pendentes.
- 2026-12-10: Revisão da Fase 6: a linha do `schtasks` impressa pelo `agendar` quebrava quando colada no PowerShell (o `\"` é escape do cmd) e tinha limite de 261 caracteres; trocada por `Register-ScheduledTask` com literais em aspas simples e `pythonw.exe`, conferida montando os objetos no PowerShell sem registrar. Sem console, cada `git` abria uma janela nova e a coleta passava de 3 min; os subprocessos agora usam `CREATE_NO_WINDOW`.
- 2026-12-10: Fase 6 publicada; CI verde 8 de 8 (testes em 3 sistemas × 2 Pythons, mais o job `pacote` em Ubuntu e Windows).
- 2026-12-10: Fase 7 implementada (`lampiao bandeja`, extra `desktop`); 236 testes passando, ruff limpo. O ícone real (`pystray`) não foi aberto em nenhuma máquina: só as funções puras e o desenho foram testados.
- 2026-12-10: Prova da Fase 7 no Windows com pystray real; a dica inicial deixou de dizer "erro" (agora "atualizando…"). Não verificados: a notificação do sistema (não disparada para não incomodar), Linux e macOS.
- 2026-12-11: Fase 8 implementada (leitores Spec Kit e Taskmaster, `lampiao contexto`, `lampiao mcp`); testes e ruff limpos. O servidor MCP foi provado só com mensagens JSON-RPC escritas à mão, sem cliente MCP real.
- 2026-12-11: Prova da Fase 8 com o cliente MCP oficial (Python SDK 2.3.0) e com o `contexto` sobre os 105 projetos reais; corrigido "1 bloqueados". Nenhum projeto local usa Spec Kit ou Taskmaster: esses leitores só foram testados com projetos fictícios.
- 2026-12-11: Versão 0.2.0 (Fases 7 e 8); a CI passa a conferir a versão lida de `lampiao/__init__.py`.
- 2026-12-11: Fase 9 implementada (painel como área de trabalho escura só com CSS); testes e ruff limpos. Provado em navegador: dica abaixo do ícone dentro da mesa, filtros por radio, âncora `#projetos`, ordem e texto sem CSS (captura). Não provado: leitor de tela, Firefox e Safari (usam `:has()` e `subgrid`), toque.
- 2026-12-11: Fase 10 implementada (camada opcional de JavaScript no painel); testes, `node --test` e ruff limpos. Provado no navegador (Chromium) servido por `http.server`: janela (abrir, minimizar, restaurar, maximizar, arrastar, Esc devolve o foco), arrastar ícone com o mouse e `Alt+→` com anúncio, busca por `Ctrl+K`, esconder com contador e marca de escondidas, `?abrir=` e restauração do estado da recarga; sem erro no console sob a CSP. Não provado: leitor de tela, Firefox, Safari, toque (arrastar ícone ignora toque), recarga automática de 5 min esperando o tempo real.
- 2026-12-11: Versão 0.3.0 (Fases 9 e 10).
- 2026-12-11: Fase 11 implementada (idioma `pt-BR` e `en`: painel, ações, bandeja, contexto, MCP, CLI e exemplo de config); testes, `node --test` e ruff limpos. Provado no navegador (Chromium) o painel em inglês servido por `http.server`. O inglês não foi revisado por um falante nativo.
- 2026-12-11: Versão 0.4.0 (Fase 11, correções do painel com os projetos reais e "blocked" em inglês).
