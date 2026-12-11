"""Progresso de cada projeto, lido do primeiro arquivo de tarefas que existir (ordem do config)."""

import re
from pathlib import Path

from lampiao.config import ErroConfig

_CHECK = re.compile(r"\s*[-*]\s*\[( |x|X|~)\]")


def _ler(arq):
    return Path(arq).read_text(encoding="utf-8", errors="replace").splitlines()


def ler_steps(arq):
    """Checkboxes e linhas de tabela cuja coluna Status é 'bloqueado'."""
    r = {"concluido": 0, "pendente": 0, "bloqueado": 0}
    col = None  # índice da coluna Status da tabela corrente
    for linha in _ler(arq):
        m = _CHECK.match(linha)
        if m:
            if m.group(1) in "xX":
                r["concluido"] += 1
            elif m.group(1) == " ":
                r["pendente"] += 1
            r["bloqueado"] += "bloqueado" in linha.lower()
        if not linha.lstrip().startswith("|"):
            col = None
            continue
        cel = [c.strip().strip("*` ").lower() for c in linha.strip().strip("|").split("|")]
        if "status" in cel:
            col = cel.index("status")
        elif col is not None and col < len(cel) and cel[col] == "bloqueado":
            r["bloqueado"] += 1
    return r


def ler_checkboxes(arq):
    """Só conta '- [ ]' e '- [x]' (e '*')."""
    r = {"concluido": 0, "pendente": 0, "bloqueado": 0}
    for linha in _ler(arq):
        m = _CHECK.match(linha)
        if m and m.group(1) in "xX":
            r["concluido"] += 1
        elif m and m.group(1) == " ":
            r["pendente"] += 1
    return r


def ler_openspec(pasta_openspec):
    """Changes ativas (changes/*/tasks.md), arquivadas (changes/archive/*) e specs vigentes (specs/*/spec.md)."""
    base = Path(pasta_openspec)
    ativas = []
    for d in sorted((base / "changes").glob("*")):
        if d.is_dir() and d.name != "archive" and not d.name.startswith("."):
            tasks = d / "tasks.md"
            c = ler_checkboxes(tasks) if tasks.is_file() else {"concluido": 0, "pendente": 0}
            ativas.append({"nome": d.name, "concluido": c["concluido"], "pendente": c["pendente"]})
    arquivo = base / "changes" / "archive"
    return {
        "concluido": sum(a["concluido"] for a in ativas),
        "pendente": sum(a["pendente"] for a in ativas),
        "bloqueado": 0,
        "changes_ativas": ativas,
        "changes_arquivadas": sum(d.is_dir() for d in arquivo.glob("*")),
        "specs": sum((d / "spec.md").is_file() for d in (base / "specs").glob("*")),
    }


LEITORES = {"openspec": ler_openspec, "STEPS.md": ler_steps, "TODO.md": ler_checkboxes, "TASKS.md": ler_checkboxes}


def coletar(cfg, projetos):
    """Põe em cada projeto 'progresso' (ou None), do primeiro arquivo de progresso_ordem que existir."""
    for nome in cfg["progresso_ordem"]:
        if nome not in LEITORES:
            raise ErroConfig(f"Arquivo desconhecido em 'progresso_ordem': {nome}.")
    for p in projetos:
        p["progresso"] = None
        for nome in cfg["progresso_ordem"]:
            arq = Path(p["pasta"]) / nome
            if nome == "openspec":
                achou = arq.is_dir() and ((arq / "changes").is_dir() or (arq / "specs").is_dir())
            else:
                achou = arq.is_file()
            if achou:
                p["progresso"] = {**LEITORES[nome](arq), "fonte": nome}
                break
