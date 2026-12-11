"""Inventário das pastas de projetos (1 nível por raiz)."""

import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

from lampiao import sanear
from lampiao.fontes import SEM_JANELA


def _git(pasta, *args):
    p = subprocess.run(
        ["git", "-C", str(pasta), *args],
        capture_output=True,
        text=True,
        timeout=10,
        encoding="utf-8",
        errors="replace",
        stdin=subprocess.DEVNULL,  # sem console o stdin herdado é inválido
        creationflags=SEM_JANELA,
    )
    return p.returncode, p.stdout.strip()


def info_git(pasta):
    try:
        rc, branch = _git(pasta, "rev-parse", "--abbrev-ref", "HEAD")
        if rc != 0:
            return None
        rc, commit = _git(pasta, "log", "-1", "--format=%cI")  # sem commits: rc != 0
        _, status = _git(pasta, "status", "--porcelain")
        rc2, frente = _git(pasta, "rev-list", "--count", "@{u}..HEAD")  # sem upstream: 0
        return {
            "branch": branch,
            "ultimo_commit": commit if rc == 0 else None,
            "sujo": len(status.splitlines()),
            "a_frente": int(frente) if rc2 == 0 and frente.isdigit() else 0,
        }
    except (subprocess.SubprocessError, OSError, ValueError):
        return None


def tipo_projeto(d):
    """Primeira regra que casar: android, node, python, php, site, docs."""
    if (d / "build.gradle").exists() or (d / "build.gradle.kts").exists():
        return "android"
    if (d / "package.json").exists():
        return "node"
    if (d / "pyproject.toml").exists() or (d / "requirements.txt").exists():
        return "python"
    if (d / "composer.json").exists():
        return "php"
    if (d / "index.html").exists():
        return "site"
    return "docs"


def atividade(d, git):
    """ISO8601 do último commit; sem git, maior mtime do 1º nível (nunca percorre a árvore)."""
    if git and git.get("ultimo_commit"):
        return git["ultimo_commit"]
    try:
        with os.scandir(d) as it:
            m = max((e.stat().st_mtime for e in it), default=None)
        if m is None:
            m = d.stat().st_mtime
        return datetime.fromtimestamp(m).astimezone().isoformat(timespec="seconds")
    except OSError:
        return None


def worktree_de(d):
    """Nome da pasta do repo principal se .git for arquivo 'gitdir: <...>/<repo>/.git/worktrees/<nome>'."""
    g = d / ".git"
    if not g.is_file():
        return None
    try:
        txt = g.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    m = re.search(r"gitdir:\s*(.+)", txt)
    if not m:
        return None
    partes = m.group(1).strip().replace("\\", "/").split("/.git/worktrees/")
    if len(partes) != 2:
        return None
    return partes[0].rstrip("/").split("/")[-1] or None


LEITURA_MAX = 4096
DESC_MAX = 220
_URL_ANY = re.compile(r"<?https?://\S+>?|www\.\S+", re.I)


def _ler(arq):
    """Só os 4 KB iniciais, nunca o arquivo todo."""
    try:
        with open(arq, "rb") as f:
            return f.read(LEITURA_MAX).decode("utf-8", errors="replace")
    except OSError:
        return None


def limpar_descricao(txt, maximo=DESC_MAX):
    """Tira markdown simples, URLs, token= e sequências longas; limita por palavra com reticências."""
    if not txt:
        return None
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", str(txt))
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = _URL_ANY.sub(" ", t)
    t = re.sub(r"(?i)\btoken=\S*", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"[`*_~]+", "", t)
    t = sanear.sanear(t).replace(sanear.OCULTO, " ")
    t = re.sub(r"\s+", " ", t).strip()
    if len(re.sub(r"[^A-Za-zÀ-ÿ]", "", t)) < 8 or " " not in t:
        return None
    frases = re.split(r"(?<=[.!?])\s+", t)
    out = frases[0]
    if len(frases) > 1 and len(out) + 1 + len(frases[1]) <= maximo:
        out += " " + frases[1]
    if len(out) > maximo:
        out = out[: maximo - 1].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"
    return out


def _paragrafo_md(texto):
    """Primeiro parágrafo de texto corrido: ignora títulos, badges, imagens, tabelas, listas, links soltos e código."""
    para, em_codigo = [], False
    for linha in [*texto.splitlines(), ""]:
        t = linha.strip()
        if t.startswith(("```", "~~~")):
            em_codigo = not em_codigo
            continue
        if em_codigo:
            continue
        sem_links = re.sub(r"!?\[[^\]]*\]\([^)]*\)|<[^>]+>|https?://\S+", "", t).strip(" |-*_>")
        ruido = (
            not t
            or t.startswith(("#", "|", "![", "[![", "<", ">", "- ", "* ", "+ ", "---", "==="))
            or re.match(r"\d+[.)] ", t)
            or not sem_links
        )
        if ruido:
            d = limpar_descricao(" ".join(para)) if para else None
            if d:
                return d
            para = []
            continue
        para.append(t)
    return None


def extrair_descricao(d):
    """Descrição de 1-2 frases a partir de README, REQUIREMENTS, CLAUDE, package.json, pyproject (nesta ordem)."""
    d = Path(d)
    for nome in ("README.md", "REQUIREMENTS.md", "CLAUDE.md"):
        t = _ler(d / nome)
        r = _paragrafo_md(t) if t else None
        if r:
            return r
    t = _ler(d / "package.json")
    if t:
        m = re.search(r'"description"\s*:\s*"((?:[^"\\]|\\.)*)"', t)
        try:
            r = limpar_descricao(json.loads('"' + m.group(1) + '"')) if m else None
        except ValueError:
            r = None
        if r:
            return r
    t = _ler(d / "pyproject.toml")
    if t:
        sec = re.search(r"(?ms)^\[project\]\s*$(.*?)(?=^\[|\Z)", t)
        m = re.search(r"(?m)^description\s*=\s*[\"'](.*?)[\"']\s*$", sec.group(1)) if sec else None
        r = limpar_descricao(m.group(1)) if m else None
        if r:
            return r
    return None


def coletar(cfg):
    ignorar, sufixos = set(cfg["ignorar"]), tuple(cfg["sufixos_copia"])
    manuais = cfg.get("projetos", {})
    vistos, saida = {}, []
    for raiz in cfg["raizes"]:
        for d in sorted(Path(raiz).iterdir(), key=lambda x: x.name.lower()):
            if not d.is_dir() or d.name in ignorar or d.name.startswith("."):
                continue
            n = vistos[d.name] = vistos.get(d.name, 0) + 1
            pid = d.name if n == 1 else f"{d.name}-{n}"
            git = info_git(d) if (d / ".git").exists() else None
            manual = limpar_descricao(manuais.get(pid, {}).get("descricao"))
            saida.append(
                {
                    "id": pid,
                    "nome": d.name,
                    "pasta": str(d),
                    "git": git,
                    "tipo": tipo_projeto(d),
                    "descricao": manual or extrair_descricao(d),
                    "atividade": atividade(d, git),
                    "worktree_de": worktree_de(d),
                    "copia": d.name.endswith(sufixos),
                    "ci": (d / ".github" / "workflows").is_dir() or (d / ".gitlab-ci.yml").is_file(),
                }
            )
    return saida
