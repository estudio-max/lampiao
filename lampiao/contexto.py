"""Contexto curto em Markdown para agentes: lê o status.json já gravado (nunca coleta) e formata."""

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

from lampiao import config
from lampiao import textos as t
from lampiao.acoes import ORDEM, _data

LIMITE = 2000
MAX_PADRAO = 8
_UM_DIA = timedelta(hours=24)


def carregar(caminho):
    """(status, None) ou (None, mensagem): ausente, ilegível ou fora do contrato v2."""
    try:
        status = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        status = None
    if (
        not isinstance(status, dict)
        or status.get("versao") != 2
        or not isinstance(status.get("projetos"), list)
        or not isinstance(status.get("acoes"), list)
    ):
        return None, t.CTX_SEM_STATUS.format(caminho=caminho)
    return status, None


def _norm(c):
    return os.path.normcase(os.path.realpath(str(c)))


def achar_projeto(status, ref=None, cwd=None):
    """Projeto por id ou nome (sem maiúsculas) ou, sem `ref`, o que contém `cwd` (vence a pasta mais longa)."""
    if ref is not None:
        r = ref.casefold()
        for chave in ("id", "nome"):
            for p in status["projetos"]:
                if str(p.get(chave, "")).casefold() == r:
                    return p
        return None
    atual, melhor, tam = _norm(cwd or os.getcwd()), None, -1
    for p in status["projetos"]:
        pasta = _norm(p["pasta"]).rstrip("\\/")
        if (atual == pasta or atual.startswith(pasta + os.sep)) and len(pasta) > tam:
            melhor, tam = p, len(pasta)
    return melhor


def linha_acao(a):
    return f"- [{t.GRAVIDADE[a['gravidade']]}] {a['titulo']} — {a['como_resolver']}"


def linhas_acoes(acoes, maximo):
    """Linhas das `maximo` primeiras ações (ordenadas por gravidade) e, se sobrar, 'e mais N'."""
    acoes = sorted(acoes, key=lambda a: ORDEM[a["gravidade"]])
    linhas = [linha_acao(a) for a in acoes[:maximo]]
    if len(acoes) > maximo:
        linhas.append(t.CTX_E_MAIS.format(n=len(acoes) - maximo))
    return linhas


def _rodape(status, agora=None):
    iso = status.get("gerado_em")
    s = t.CTX_STATUS_DE.format(quando=_data(iso))
    try:
        dt = datetime.fromisoformat(iso)
        if (agora or datetime.now().astimezone()).astimezone() - dt.astimezone() > _UM_DIA:
            s += t.CTX_ANTIGO
    except (TypeError, ValueError):
        pass
    return f"_{s}_"


def _montar(corpo, rodape, limite=LIMITE):
    """Corpo + rodapé em no máximo `limite` caracteres: o corte (com '…') só come o corpo."""
    texto = "\n".join(corpo)
    reserva = limite - len(rodape) - 2
    if len(texto) > reserva:
        texto = texto[: max(reserva - 1, 0)].rstrip() + "…"
    return f"{texto}\n\n{rodape}"


def _progresso(p):
    if p is None:
        return t.SEM_PROGRESSO
    total = p["concluido"] + p["pendente"] + p["bloqueado"]
    if total == 0:
        return t.SEM_PASSOS
    s = t.CTX_CONCLUIDOS.format(
        c=p["concluido"], total=total, pct=round(100 * p["concluido"] / total), fonte=p["fonte"]
    )
    return s + (
        ", " + (t.CTX_BLOQUEADO_UM if p["bloqueado"] == 1 else t.CTX_BLOQUEADOS.format(n=p["bloqueado"]))
        if p["bloqueado"]
        else ""
    )


def _git(g):
    if not g:
        return t.SEM_GIT
    partes = [t.CTX_BRANCH.format(nome=g["branch"])]
    if g["sujo"]:
        partes.append((t.CTX_SUJO_UM if g["sujo"] == 1 else t.CTX_SUJO_VARIOS).format(n=g["sujo"]))
    if g["a_frente"]:
        partes.append((t.CTX_FRENTE_UM if g["a_frente"] == 1 else t.CTX_FRENTE_VARIOS).format(n=g["a_frente"]))
    return ", ".join(partes + ([t.LIMPO] if len(partes) == 1 else []))


def texto_projeto(status, p, maximo=MAX_PADRAO, agora=None):
    acoes = [a for a in status["acoes"] if a.get("projeto_id") == p["id"]]
    corpo = [
        t.CTX_TITULO_PROJETO.format(nome=p["nome"]),
        "",
        f"- {t.CTX_PROGRESSO.format(texto=_progresso(p.get('progresso')))}",
        f"- {t.CTX_GIT.format(partes=_git(p.get('git')))}",
        "",
        t.CTX_SECAO_ACOES,
        *(linhas_acoes(acoes, maximo) or [t.CTX_NADA_PROJETO]),
    ]
    return _montar(corpo, _rodape(status, agora))


def texto_geral(status, maximo=MAX_PADRAO, agora=None):
    acoes = status["acoes"]
    n = {g: sum(a["gravidade"] == g for a in acoes) for g in ORDEM}
    corpo = [t.CTX_TITULO_GERAL, ""]
    if acoes:
        corpo.append(t.CTX_CONTAGEM.format(n=len(acoes), criticas=n["critica"], avisos=n["aviso"], infos=n["info"]))
    corpo += ["", t.CTX_SECAO_ACOES, *(linhas_acoes(acoes, maximo) or [t.CTX_NADA_GERAL])]
    return _montar(corpo, _rodape(status, agora))


def texto_worktrees(status, p):
    """Bloco '### Worktrees' do repositório do projeto, ou '' se não houver."""
    itens = ((status.get("worktrees") or {}).get(p["id"]) or {}).get("itens") or []
    if not itens:
        return ""
    linhas = [
        t.CTX_WORKTREE.format(
            pasta=i["pasta"], branch=i["branch"], estado=t.ESTADO_WORKTREE.get(i["estado"], i["estado"])
        )
        for i in itens
    ]
    return "\n".join([t.CTX_SECAO_WORKTREES, *linhas])


def executar(args):
    """`lampiao contexto`: nunca falha (código 0): um hook de início de sessão não pode travar a sessão."""
    caminho = Path(args.status) if args.status else config.caminho(args.config).parent / "status.json"
    status, erro = carregar(caminho)
    if erro:
        print(f"lampiao: {erro}", file=sys.stderr)
        return 0
    maximo = max(args.max, 1)
    p = achar_projeto(status, args.projeto)
    if args.projeto and p is None:
        print(f"lampiao: {t.CTX_SEM_PROJETO.format(ref=args.projeto)}", file=sys.stderr)
        return 0
    print(texto_projeto(status, p, maximo) if p else texto_geral(status, maximo))
    return 0
