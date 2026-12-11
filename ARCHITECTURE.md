# ARCHITECTURE — Lampião

## Estado atual (Fase 8)
- `lampiao/config.py`: lê o `config.toml` (`raizes`, `ignorar`, `fontes`, `progresso_ordem`, `sufixos_copia`, `[projetos.<id>]`, `[rotinas]` com `[[rotinas.ssh]]`, `[saldos]` com `[[saldos.api]]`) e levanta `ErroConfig` com mensagem em português. Exemplo comentado em `config.exemplo.toml`.
- `lampiao/fontes/`: `projetos.py` (inventário, git, descrição, ids únicos), `progresso.py` (dicionário `LEITORES`: `openspec`, `speckit`, `taskmaster`, `STEPS.md`, `TODO.md`, `TASKS.md`; `_achar` decide se o método existe na pasta do projeto: pasta `openspec/`, `.specify/` mais algum `specs/*/tasks.md`, `.taskmaster/tasks/tasks.json` ou o arquivo pelo nome; o leitor `openspec` devolve também `changes_ativas`, `changes_arquivadas` e `specs`, o `speckit` devolve `features`, e o `taskmaster` aceita `tasks.json` com ou sem etiquetas e levanta `ValueError` se o JSON for inesperado), `worktrees.py` (auditoria A/B/C/D/P), `rotinas.py` (opt-in: Agendador do Windows via PowerShell, `crontab -l` local e por SSH com `BatchMode=yes`, um comando por servidor e por coleta; runner injetável; `interpretar_windows`/`interpretar_crontab` puras; cron não registra resultado, então só o Windows aponta falha), `saldos.py` (opt-in: registro manual em TOML do usuário e APIs Anthropic e OpenAI (gasto de 30 dias, chave de administrador), OpenRouter e DeepSeek (saldo); `buscar` e `ambiente` injetáveis, `interpretar_*` puras, cada conta isolada; a chave é lida de `os.environ` só na hora, vai só no cabeçalho e nunca no config, no status, no painel ou em mensagem de erro).
- `lampiao/acoes.py`: `derivar(status, cfg)` pura; regras de worktrees, git sujo, passos bloqueados, change OpenSpec pronta para arquivar (só exibe o comando), fonte com erro, `[projetos.*]` inexistente, rotina que falhou e origem de rotinas indisponível; de saldos: esgotado (crítica), acaba em até `alerta_dias` (aviso), aviso da conta e conta indisponível com orientação conforme o erro.
- `lampiao/sanear.py`: remove URLs, `token=`, prefixos de chave (`ghp_`, `github_pat_`, `sk-`, `xox[bp]-`, `AKIA`) e sequências longas; `verificar_status` barra o que sobrar.
- `lampiao/coleta.py`: `montar(cfg)` roda cada fonte dentro de `seguro()` (falha vira `{"erro": ...}`); `gravar(status, saida)` verifica e grava de forma atômica.
- `lampiao/painel.py`: `gerar(status)` pura devolve o HTML completo (tudo escapado, sem `<script>`, sem recursos externos, conteúdo inteiro legível sem JS e sem CSS); `gravar(html, saida)` grava de forma atômica.
- `lampiao/textos.py`: textos visíveis do painel (gravidade, estados de worktree, títulos, rodapé).
- `lampiao/agendar.py`: `texto(plataforma, python, config, pasta, minutos)` pura; monta o `Register-ScheduledTask` em PowerShell (Windows; literais em aspas simples, `pythonw.exe`) ou a linha de crontab (demais, com arredondamento para um intervalo válido). Só texto: nada é criado nem executado.
- `ocultos.txt` (na pasta do `config.toml`, um item por linha, `#` comenta, gravação atômica): `config.carregar` o lê em `cfg["ocultos"]`; `coleta.ocultar` tira das `acoes` as de chave ou `projeto_id` ocultos, marca `oculto: true` nos projetos (que continuam em `projetos`) e põe `ocultos` e `acoes_ocultas` no status (só quando há itens). `acoes.derivar` não muda: o filtro fica em `montar`. O painel esconde os projetos ocultos, conta os alertas ocultos e lista os itens na seção Ocultos.
- CLI: `lampiao atualizar [--config] [--pasta]` (coleta e gera `status.json` e `painel.html` numa chamada; pasta padrão = a do `config.toml`, que `config.caminho` resolve), `lampiao agendar [--config] [--pasta] [--minutos]`, `lampiao ocultar [--desfazer|--listar] [item...]`, `lampiao coletar [--config] [--saida]`, `lampiao gerar [--status] [--saida]` (códigos 3 e 4), `lampiao exemplo-config`, `--version`.
- **Contrato v2** (`status.json`, schema em `lampiao/schema/status-v2.json`): `versao` (2), `gerado_em`, `lampiao`, `duracao_s`, `fontes` (`"ok"` ou `{"erro"}`), `projetos` (cada um com `progresso` ou `null`), `worktrees` (por repositório: `base`, `itens`, `erro`), `rotinas` (opcional, só com a fonte ligada: por origem `erro` e `itens` com `nome`, `agenda`, `comando`, `ultima_execucao`, `proxima_execucao`, `resultado`, `falhou`; o painel nunca mostra o destino do ssh) `saldos` (opcional, só com a fonte ligada: por conta `origem` `api`|`manual`, `provedor`, `erro`, `moeda`, `saldo`, `gasto_30d`, `consumo_dia`, `dias_restantes`, `atualizado_em`, `aviso`) e `acoes` (`gravidade`, `titulo`, `detalhe`, `projeto_id`, `origem`, `como_resolver`, `chave`); opcionais `ocultos` (lista) e `acoes_ocultas` (inteiro), e `oculto` (booleano) em cada projeto. Sem hostname e sem chave de API.
- `lampiao/contexto.py` e `lampiao/mcp.py` (Fase 8, ponte com agentes, só leitura): `contexto.py` lê o `status.json` já gravado (nunca coleta) e formata Markdown curto (limite de 2000 caracteres, o corte só come o corpo, nunca o rodapé com a data do status); `lampiao contexto` sempre sai com 0 (aviso no stderr se o status faltar). `mcp.py` é um servidor MCP via stdio (JSON-RPC 2.0, uma mensagem por linha, bytes UTF-8 em `sys.stdin.buffer` e `sys.stdout.buffer`; versões 2025-11-25, 2025-06-18, 2025-03-26 e 2024-11-05) com as ferramentas `resumo`, `acoes` e `projeto`, que reaproveitam as funções de formatação do `contexto.py`; `despachar` é pura (dict para dict) e o status é relido a cada chamada. Nada aqui executa comandos, coleta sob demanda ou grava arquivos.
- `lampiao/bandeja.py` (extra `desktop`, fora do núcleo): `resumo`, `novas_criticas` e `desenhar` são testáveis sem `pystray`; `rodar` monta o `pystray.Icon` (menu Abrir painel, Atualizar agora, Sair) e uma thread daemon que chama `__main__.atualizar(..., imprimir=False)` ao abrir e a cada N minutos, troca ícone e dica e notifica críticas novas. `pystray` e `PIL` só são importados dentro das funções (o `pystray` escolhe o backend na importação). Entradas: `lampiao bandeja` e o gui-script `lampiao-bandeja`; sem o extra, código 5.
- Testes em `tests/` (pytest; o teste do schema usa `jsonschema`, só de teste). Lint com ruff (configuração em `pyproject.toml`).
- CI no GitHub Actions: job `testes` (Python 3.11 e 3.13 em Ubuntu, Windows e macOS) e job `pacote` (gera o wheel, instala num venv limpo e roda `lampiao atualizar`, em Ubuntu e Windows).

## Desenho desejado
```
config.toml (do usuário)  →  lampiao coletar  →  status.json (contrato v2)  →  lampiao gerar  →  painel.html
                              fontes/                                              (estático, sem JS obrigatório)
                               projetos, progresso, worktrees, rotinas, saldos
                              acoes.derivar(status)   (pura)
                              sanear                  (filtro de segredos)
```

- **Fonte** = um módulo em `lampiao/fontes/` com `coletar(cfg)` (leitura de disco/rede) e `interpretar(bruto)` (pura, testada com amostras). Registrada por nome no `config.toml`. Sem sistema de plugins.
- **Falha isolada**: cada fonte roda dentro de um envoltório que devolve `{"erro": "..."}` em vez de propagar.
- **Painel**: HTML gerado em Python; JS só melhora (filtros, animações), ligado por uma classe que o próprio JS põe.
- **Opcional, fora do núcleo**: app de desktop e script de publicação por SSH.

## Decisões
| Decisão | Motivo |
|---|---|
| Python 3.11+ e só stdlib (`tomllib`, `json`, `subprocess`, `urllib`) | Instalação sem atrito; `tomllib` entra no 3.11 |
| HTML estático em vez de PHP | Abre com dois cliques; qualquer hospedagem estática serve |
| Licença MIT | Simples e conhecida |
| Português primeiro | Público inicial; textos num módulo para tradução futura |
