"""Sanitização de texto vindo das fontes e verificação final do status.json."""

import re

_URL = re.compile(r"https?://\S+", re.I)
_TOKEN = re.compile(r"token=\S*", re.I)
_PREFIXO = re.compile(r"(?<![A-Za-z0-9])(?:ghp_|github_pat_|sk-|xox[bp]-|AKIA)[A-Za-z0-9_-]{16,}")
_LONGA = re.compile(r"[A-Za-z0-9_-]{24,}")
OCULTO = "[oculto]"

# Únicos campos onde 24+ caracteres alfanuméricos são legítimos (ids, hash de commit, caminhos, datas).
CAMPOS_LIVRES = {
    "id",
    "projeto_id",
    "commit",
    "ultimo_commit",
    "pasta",
    "branch",
    "worktree_de",
    "chave",
    "gerado_em",
    "descricao",
}

# Em itens locais (projetos, ações, worktrees) nomes, caminhos e comandos também podem ser longos.
# Tokens, prefixos de chave e URLs continuam proibidos em TODOS os campos (checagem abaixo).
LIVRES_LOCAIS = {"nome", "titulo", "detalhe", "caminho", "comando", "como_resolver", "orientacao"}
ORIGENS_LOCAIS = ("projetos", "progresso", "worktrees", "config", "fontes", "saldos")


def sanear(texto):
    t = _URL.sub(OCULTO, str(texto))
    t = _TOKEN.sub(OCULTO, t)
    t = _PREFIXO.sub(OCULTO, t)
    return _LONGA.sub(OCULTO, t)


def verificar_status(status):
    """Levanta ValueError (sem citar o conteúdo) se achar padrão proibido."""

    def anda(v, caminho, livre):
        if isinstance(v, dict):
            local = "pasta" in v or v.get("origem") in ORIGENS_LOCAIS
            livres = CAMPOS_LIVRES | (LIVRES_LOCAIS if local else set())
            for k, x in v.items():
                anda(x, f"{caminho}.{k}", k in livres)
        elif isinstance(v, list):
            for i, x in enumerate(v):
                anda(x, f"{caminho}[{i}]", livre)
        elif isinstance(v, str):
            if _URL.search(v):
                raise ValueError(f"url em {caminho}")
            if "token=" in v.lower() or _PREFIXO.search(v):
                raise ValueError(f"padrao proibido em {caminho}")
            if not livre and _LONGA.search(v):
                raise ValueError(f"sequencia longa em {caminho}")

    anda(status, "$", False)
