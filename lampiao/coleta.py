"""Orquestra as fontes e produz o status.json (contrato v2)."""

import json
import os
import time
from datetime import datetime
from pathlib import Path

from lampiao import __version__, acoes, sanear
from lampiao import textos as t
from lampiao.fontes import progresso, projetos, rotinas, saldos, worktrees


def seguro(fn, *args):
    """(resultado, 'ok') ou (None, {'erro': ...}): uma fonte com falha não derruba a coleta."""
    try:
        return fn(*args), "ok"
    except Exception as e:
        return None, {"erro": sanear.sanear(f"{type(e).__name__}: {e}")[:200]}


def ocultar(status, ocultos):
    """Tira das ações as de itens ocultos (chave da ação ou id do projeto) e marca os projetos ocultos."""
    if not ocultos:
        return
    itens = set(ocultos)
    antes = len(status["acoes"])
    status["acoes"] = [a for a in status["acoes"] if a["chave"] not in itens and a["projeto_id"] not in itens]
    for p in status["projetos"]:
        if p["id"] in itens:
            p["oculto"] = True
    status["ocultos"] = sorted(itens)
    status["acoes_ocultas"] = antes - len(status["acoes"])


def montar(cfg):
    t0 = time.monotonic()
    ligadas = cfg["fontes"]
    fontes, projs, wts = {}, [], {}
    if "projetos" in ligadas:
        r, fontes["projetos"] = seguro(projetos.coletar, cfg)
        projs = r or []
    if "progresso" in ligadas:
        _, fontes["progresso"] = seguro(progresso.coletar, cfg, projs)
    for p in projs:
        p.setdefault("progresso", None)
    if "worktrees" in ligadas:
        r, fontes["worktrees"] = seguro(worktrees.coletar, projs)
        wts = r or {}
    rot = None
    if "rotinas" in ligadas:
        r, fontes["rotinas"] = seguro(rotinas.coletar, cfg)
        rot = r or {}
    sal = None
    if "saldos" in ligadas:
        r, fontes["saldos"] = seguro(saldos.coletar, cfg)
        sal = r or {}
    status = {
        "versao": 2,
        "gerado_em": datetime.now().astimezone().isoformat(timespec="seconds"),
        "lampiao": __version__,
        "idioma": t.IDIOMA,
        "duracao_s": 0.0,
        "fontes": fontes,
        "projetos": projs,
        "worktrees": wts,
    }
    if rot is not None:
        status["rotinas"] = rot
    if sal is not None:
        status["saldos"] = sal
    status["acoes"] = acoes.derivar(status, cfg)
    ocultar(status, cfg.get("ocultos", []))
    status["duracao_s"] = round(time.monotonic() - t0, 2)
    return status


def gravar(status, saida):
    """Verifica segredos e grava de forma atômica. Se a verificação falhar, não grava e levanta ValueError."""
    sanear.verificar_status(status)
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    tmp = saida.with_name(f"{saida.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, saida)
    finally:
        tmp.unlink(missing_ok=True)
