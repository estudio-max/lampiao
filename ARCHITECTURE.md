# ARCHITECTURE — Lampião

## Estado atual (Fase 0)
- Pacote Python `lampiao/` com `__init__.py` (versão) e `__main__.py` (CLI com `--version`).
- Testes em `tests/` (pytest). Lint com ruff (configuração em `pyproject.toml`).
- CI no GitHub Actions: Python 3.11 e 3.13 em Ubuntu, Windows e macOS.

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
