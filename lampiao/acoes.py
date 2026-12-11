"""Regras que transformam o status em lista de ações (função pura)."""

import os
import re
import unicodedata
from datetime import datetime

from lampiao import textos as t

ORDEM = {"critica": 0, "aviso": 1, "info": 2}


def slug(t):
    """ASCII [a-z0-9._-]: sem acento, minúsculo, resto vira '-'. Os ':' ficam reservados como separador da chave."""
    t = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9._-]+", "-", t.lower()).strip("-") or "x"


def chave(tipo, *partes):
    return ":".join([tipo] + [slug(x) for x in partes])


def pl(n, um, varios):
    return f"{n} {um if n == 1 else varios}"


def _norm(c):
    return os.path.normcase(os.path.normpath(str(c))) if c else None


def _data(iso):
    try:
        return datetime.fromisoformat(iso).strftime(t.FORMATO_DATA_HORA)
    except (TypeError, ValueError):
        return str(iso)


def valor(v, moeda=None):
    """1234.5 -> '1.234,50' em português e '1,234.50' em inglês (e '... USD' com moeda)."""
    s = f"{v:,.2f}".replace(",", "x").replace(".", t.SEP_DECIMAL).replace("x", t.SEP_MILHAR)
    return f"{s} {moeda}" if moeda else s


valor_pt = valor  # nome antigo, mantido para quem já o usa


def _data_curta(iso):
    """Só a data (no formato do idioma) de uma data ou data-hora ISO."""
    try:
        return datetime.fromisoformat(iso).strftime(t.FORMATO_DATA)
    except (TypeError, ValueError):
        return str(iso)


def _detalhe_saldo(s):
    partes = []
    if s.get("saldo") is not None:
        partes.append(t.A_SALDO_DE.format(valor=valor(s["saldo"], s.get("moeda"))))
    if s.get("consumo_dia") is not None:
        partes.append(t.A_CONSUMO_DE.format(valor=valor(s["consumo_dia"], s.get("moeda"))))
    texto = ", ".join(partes) or t.A_SEM_DADOS_SALDO
    if s.get("atualizado_em"):
        texto += t.A_EM_DATA.format(data=_data_curta(s["atualizado_em"]))
    return texto[0].upper() + texto[1:] + "."


def _erro_saldo(s):
    """Como resolver um erro de conta de saldos, conforme o tipo do erro."""
    erro = s.get("erro") or ""
    if t.A_MARCA_VAR_NAO_DEFINIDA in erro:
        return t.A_ERRO_VAR
    if re.search(r"HTTP (401|403)", erro):
        return t.A_ERRO_CHAVE_RECUSADA + (t.A_ERRO_CHAVE_ADMIN if s.get("provedor") in ("anthropic", "openai") else "")
    return t.A_ERRO_GENERICO


def _tit_a(n):
    return pl(n, t.A_WT_A_UM, t.A_WT_A_VARIOS)


def _tit_b(n):
    return pl(n, t.A_WT_B_UM, t.A_WT_B_VARIOS)


def _tit_c(n):
    return (t.A_WT_C_UM if n == 1 else t.A_WT_C_VARIOS).format(n=n)


def derivar(status, cfg=None):
    """Lista de ações do status. `cfg` (opcional) permite conferir os ids de [projetos.*] do config."""
    acoes = []

    def add(grav, titulo, detalhe, projeto_id, origem, como, ch):
        acoes.append(
            {
                "gravidade": grav,
                "titulo": titulo,
                "detalhe": detalhe,
                "projeto_id": projeto_id,
                "origem": origem,
                "como_resolver": como,
                "chave": ch,
            }
        )

    fontes = status.get("fontes")
    for nome, est in (fontes if isinstance(fontes, dict) else {}).items():
        if isinstance(est, dict) and est.get("erro"):
            add(
                "aviso",
                t.A_FONTE_ERRO_TIT.format(nome=nome),
                est["erro"],
                None,
                "fontes",
                t.A_FONTE_ERRO_COMO,
                chave("fonte-erro", nome),
            )

    rot = status.get("rotinas") if isinstance(status.get("rotinas"), dict) else {}
    for origem, r in rot.items():
        if not isinstance(r, dict):
            continue
        local = origem == "local"
        if r.get("erro"):
            add(
                "aviso",
                t.A_ROT_INDISP_TIT.format(origem=origem),
                r["erro"],
                None,
                "rotinas",
                t.A_ROT_INDISP_COMO_LOCAL if local else t.A_ROT_INDISP_COMO_REMOTA,
                chave("rotinas-erro", origem),
            )
        for i in r.get("itens") or []:
            if not i.get("falhou"):
                continue
            nome = i.get("nome", "")
            resultado = i.get("resultado", "")
            m = re.search(r"\(([^()]*)\)\s*$", resultado)  # "falhou (0x1)" / "failed (0x1)" -> "0x1"
            res = m.group(1) if m else resultado
            quando = i.get("ultima_execucao")
            add(
                "aviso",
                (t.A_ROT_FALHOU_LOCAL if local else t.A_ROT_FALHOU_REMOTA).format(origem=origem, nome=nome),
                t.A_ROT_DET_COM_DATA.format(quando=_data(quando), res=res)
                if quando
                else t.A_ROT_DET_SEM_DATA.format(res=res),
                None,
                "rotinas",
                (t.A_ROT_COMO_LOCAL if local else t.A_ROT_COMO_REMOTA).format(nome=nome, origem=origem),
                chave("rotina-falhou", origem, nome),
            )

    sal = status.get("saldos") if isinstance(status.get("saldos"), dict) else {}
    alerta = ((cfg or {}).get("saldos") or {}).get("alerta_dias", 7)
    for nome, s in sal.items():
        if not isinstance(s, dict):
            continue
        # a chave da ação não muda com o idioma: a conta do registro manual tem sempre o nome em português
        id_conta = "Registro manual" if nome == t.SAL_REGISTRO_MANUAL else nome
        manual = s.get("origem") == "manual"
        recarregar = t.A_RECARREGAR_MANUAL if manual else t.A_RECARREGAR_API
        if s.get("erro"):
            add(
                "aviso",
                t.A_SALDO_INDISP_TIT.format(nome=nome),
                s["erro"],
                None,
                "saldos",
                _erro_saldo(s),
                chave("saldo-erro", id_conta),
            )
        dias = s.get("dias_restantes")
        if dias is not None and dias <= 0:
            add(
                "critica",
                t.A_SALDO_ESGOTADO_TIT.format(nome=nome),
                _detalhe_saldo(s),
                None,
                "saldos",
                recarregar,
                chave("saldo-esgotado", id_conta),
            )
        elif dias is not None and dias <= alerta:
            add(
                "aviso",
                t.A_SALDO_ACABA_TIT.format(prazo=pl(max(1, round(dias)), t.DIA_UM, t.DIA_VARIOS), nome=nome),
                _detalhe_saldo(s),
                None,
                "saldos",
                recarregar,
                chave("saldo-acaba", id_conta),
            )
        if s.get("aviso"):
            add(
                "aviso",
                t.A_SALDO_AVISO_TIT.format(nome=nome),
                s["aviso"],
                None,
                "saldos",
                t.A_SALDO_AVISO_COMO,
                chave("saldo-aviso", id_conta),
            )

    projetos = status.get("projetos")
    projetos = projetos if isinstance(projetos, list) else []

    if cfg and isinstance(fontes, dict) and fontes.get("projetos") == "ok":
        ids = {p.get("id") for p in projetos}
        for pid in cfg.get("projetos", {}):
            if pid not in ids:
                add(
                    "aviso",
                    t.A_CONFIG_PROJ_TIT,
                    pid,
                    pid,
                    "config",
                    t.A_CONFIG_PROJ_COMO.format(pid=pid),
                    chave("config-projeto-inexistente", pid),
                )

    wts = status.get("worktrees") if isinstance(status.get("worktrees"), dict) else {}
    membros = set()  # projetos cobertos por uma ação agrupada por repositório
    for repo, w in wts.items():
        if not isinstance(w, dict) or w.get("erro") or not w.get("itens"):
            continue
        caminhos = {_norm(i.get("caminho")) for i in w["itens"]}
        membros |= {
            p.get("id")
            for p in projetos
            if p.get("id") == repo or p.get("worktree_de") == repo or _norm(p.get("pasta")) in caminhos
        }
        for estado, grav, fn in (("A", "aviso", _tit_a), ("B", "aviso", _tit_b), ("C", "info", _tit_c)):
            nomes = [i["pasta"] for i in w["itens"] if i.get("estado") == estado]
            if not nomes:
                continue
            n = len(nomes)
            lista = ", ".join(nomes[:6]) + (t.A_E_MAIS.format(n=n - 6) if n > 6 else "")
            como = {"A": t.A_WT_A_COMO, "B": t.A_WT_B_COMO, "C": t.A_WT_C_COMO}[estado].format(repo=repo)
            add(grav, f"{repo}: {fn(n)}", lista, repo, "worktrees", como, chave("worktrees-" + estado.lower(), repo))

    for p in projetos:
        sujo = 0 if p.get("id") in membros else (p.get("git") or {}).get("sujo", 0)
        if sujo > 0:
            add(
                "aviso" if sujo > 20 else "info",
                t.A_SUJO_TIT.format(id=p["id"]),
                t.A_SUJO_DET.format(arquivos=pl(sujo, t.A_ARQUIVO_ALTERADO, t.A_ARQUIVOS_ALTERADOS)),
                p["id"],
                "projetos",
                t.A_SUJO_COMO.format(pasta=p.get("pasta") or p["id"]),
                chave("git-sujo", p["id"]),
            )
        prog = p.get("progresso") or {}
        bloq = prog.get("bloqueado", 0)
        if bloq > 0:
            fonte = prog.get("fonte", t.A_ARQ_PROGRESSO)
            add(
                "aviso",
                t.A_BLOQ_TIT.format(id=p["id"]),
                t.A_BLOQ_DET.format(linhas=pl(bloq, t.A_LINHA_BLOQUEADA, t.A_LINHAS_BLOQUEADAS), fonte=fonte),
                p["id"],
                "progresso",
                t.A_BLOQ_COMO.format(
                    fonte=fonte,
                    id=p["id"],
                    passos=t.A_BLOQ_PASSO_UM if bloq == 1 else t.A_BLOQ_PASSOS.format(n=bloq),
                ),
                chave("passos-bloqueados", p["id"]),
            )

        for c in prog.get("changes_ativas", []):
            if c["concluido"] > 0 and c["pendente"] == 0:
                add(
                    "info",
                    t.A_OPENSPEC_TIT.format(id=p["id"], nome=c["nome"]),
                    t.A_OPENSPEC_DET.format(n=c["concluido"], nome=c["nome"]),
                    p["id"],
                    "progresso",
                    t.A_OPENSPEC_COMO.format(nome=c["nome"]),
                    chave("openspec-arquivar", p["id"], c["nome"]),
                )

    vistas = {}
    for a in acoes:  # colisão de slug (nomes que só diferem em maiúsculas/acentos): sufixo -2, -3...
        n = vistas.get(a["chave"], 0) + 1
        vistas[a["chave"]] = n
        if n > 1:
            a["chave"] += f"-{n}"
    return sorted(acoes, key=lambda a: ORDEM[a["gravidade"]])  # estável
