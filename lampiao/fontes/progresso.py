"""Progresso de cada projeto, lido do primeiro arquivo de tarefas que existir (ordem do config)."""

import json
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


def ler_speckit(pasta_projeto):
    """Spec Kit: soma os checkboxes de specs/*/tasks.md, com o andamento de cada feature."""
    features = []
    for tasks in sorted(Path(pasta_projeto, "specs").glob("*/tasks.md")):
        c = ler_checkboxes(tasks)
        features.append({"nome": tasks.parent.name, "concluido": c["concluido"], "pendente": c["pendente"]})
    return {
        "concluido": sum(x["concluido"] for x in features),
        "pendente": sum(x["pendente"] for x in features),
        "bloqueado": 0,
        "features": features,
    }


def _tarefas_taskmaster(dados):
    if not isinstance(dados, dict):
        raise ValueError("tasks.json inesperado: a raiz deve ser um objeto")
    if "tasks" in dados:
        lista = dados["tasks"]
    else:  # com etiquetas: vale 'master' se existir, senão somam-se todas
        etiquetas = [dados["master"]] if "master" in dados else list(dados.values())
        lista = []
        for e in etiquetas:
            if not isinstance(e, dict) or not isinstance(e.get("tasks"), list):
                raise ValueError("tasks.json inesperado: etiqueta sem lista 'tasks'")
            lista += e["tasks"]
    if not isinstance(lista, list):
        raise ValueError("tasks.json inesperado: 'tasks' deve ser uma lista")
    return lista


def ler_taskmaster(arq):
    """Taskmaster: tarefas de nível superior de .taskmaster/tasks/tasks.json (com ou sem etiquetas)."""
    try:
        dados = json.loads(Path(arq).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ValueError(f"tasks.json ilegível ou inválido ({type(e).__name__})") from e
    r = {"concluido": 0, "pendente": 0, "bloqueado": 0}
    for t in _tarefas_taskmaster(dados):
        if not isinstance(t, dict):
            raise ValueError("tasks.json inesperado: tarefa que não é objeto")
        st = str(t.get("status") or "").strip().lower()
        if st in ("done", "completed"):
            r["concluido"] += 1
        elif st == "blocked":
            r["bloqueado"] += 1
        elif st not in ("cancelled", "canceled"):
            r["pendente"] += 1
    return r


LEITORES = {
    "openspec": ler_openspec,
    "speckit": ler_speckit,
    "taskmaster": ler_taskmaster,
    "STEPS.md": ler_steps,
    "TODO.md": ler_checkboxes,
    "TASKS.md": ler_checkboxes,
}


def _achar(pasta, nome):
    """Caminho que o leitor `nome` recebe, ou None se o projeto não usa esse método."""
    base = Path(pasta)
    if nome == "openspec":
        d = base / "openspec"
        return d if d.is_dir() and ((d / "changes").is_dir() or (d / "specs").is_dir()) else None
    if nome == "speckit":
        return base if (base / ".specify").is_dir() and any(base.glob("specs/*/tasks.md")) else None
    arq = base / ".taskmaster" / "tasks" / "tasks.json" if nome == "taskmaster" else base / nome
    return arq if arq.is_file() else None


def coletar(cfg, projetos):
    """Põe em cada projeto 'progresso' (ou None), do primeiro método de progresso_ordem que existir."""
    for nome in cfg["progresso_ordem"]:
        if nome not in LEITORES:
            raise ErroConfig(f"Arquivo desconhecido em 'progresso_ordem': {nome}.")
    for p in projetos:
        p["progresso"] = None
        for nome in cfg["progresso_ordem"]:
            alvo = _achar(p["pasta"], nome)
            if alvo is not None:
                p["progresso"] = {**LEITORES[nome](alvo), "fonte": nome}
                break
