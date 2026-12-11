"""Painel HTML estático a partir do status (contrato v2). Função pura, sem JS e sem recursos externos."""

import os
from datetime import datetime, timedelta
from html import escape
from pathlib import Path

from lampiao import textos as t
from lampiao.acoes import ORDEM, chave, slug, valor_pt

CSS = """
:root{--fg:#1a1a1a;--bg:#fff;--mut:#505050;--bd:#c8c8c8;--ac:#0b5cad}
@media (prefers-color-scheme:dark){:root{--fg:#ececec;--bg:#161616;--mut:#b4b4b4;--bd:#444;--ac:#7db7f5}}
body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--fg);background:var(--bg);
max-width:72rem;margin:0 auto;padding:1rem;line-height:1.5}
a{color:var(--ac)}
a:focus-visible,summary:focus-visible{outline:3px solid #ff9f1a;outline-offset:2px}
.pular{position:absolute;left:-999px}.pular:focus{position:static}
.rolagem{overflow-x:auto}
table{border-collapse:collapse;width:100%}
th,td{border:1px solid var(--bd);padding:.4rem .6rem;text-align:left;vertical-align:top}
caption{text-align:left;font-weight:600;padding:.4rem 0}
.mut{color:var(--mut)}
article{border:1px solid var(--bd);border-radius:6px;padding:.5rem 1rem;margin:.75rem 0}
.selo{display:inline-block;padding:0 .5rem;border-radius:4px;font-size:.85em;font-weight:700;margin-right:.25rem}
.selo-critica{background:#8a1111;color:#fff}.selo-aviso{background:#ffd966;color:#3d2e00}
.selo-info{background:#d8e6f7;color:#0a3560}
code{font-family:ui-monospace,Consolas,monospace;word-break:break-all}
"""


def _e(v):
    return escape(str(v), quote=True)


def _data(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m/%Y %H:%M")
    except (TypeError, ValueError):
        return str(iso)


def _quando(iso):
    return f'<time datetime="{_e(iso)}">{_e(_data(iso))}</time>' if iso else ""


def _acoes(status, ids):
    acoes = status.get("acoes", [])
    h = [f'<section id="acoes" aria-labelledby="h-acoes"><h2 id="h-acoes">{t.SECAO_ACOES} ({len(acoes)})</h2>']
    n = status.get("acoes_ocultas", 0)
    if n:
        h.append(f"<p>{t.ALERTAS_OCULTOS_UM if n == 1 else t.ALERTAS_OCULTOS_VARIOS.format(n=n)}</p>")
    if not acoes:
        h.append(f"<p>{t.VAZIO_ACOES}</p>")
    for g in sorted(ORDEM, key=ORDEM.get):
        grupo = [a for a in acoes if a["gravidade"] == g]
        if not grupo:
            continue
        rot = t.GRAVIDADE[g]
        h.append(f"<h3>{rot} ({len(grupo)})</h3>")
        for a in grupo:
            h.append(
                f'<article><h4><span class="selo selo-{g}">{rot}</span> {_e(a["titulo"])}</h4>'
                f"<p>{_e(a['detalhe'])}</p>"
                f"<p><strong>{t.COMO_RESOLVER}</strong> {_e(a['como_resolver'])}</p>"
            )
            if a.get("projeto_id") in ids:
                h.append(f'<p><a href="#projeto-{_e(slug(a["projeto_id"]))}">{t.VER_PROJETO}</a></p>')
            cmd = _e(t.CMD_OCULTAR.format(chave=a["chave"]))
            h.append(f'<p class="mut">{t.PARA_OCULTAR} <code>{cmd}</code></p></article>')
    h.append("</section>")
    return "".join(h)


def _progresso(p):
    if p is None:
        return t.SEM_PROGRESSO
    total = p["concluido"] + p["pendente"] + p["bloqueado"]
    if total == 0:
        return t.SEM_PASSOS
    pct = round(100 * p["concluido"] / total)
    s = f"{p['concluido']} de {total} concluídos ({pct}%)"
    if p["bloqueado"]:
        s += f", {p['bloqueado']} bloqueado" + ("s" if p["bloqueado"] > 1 else "")
    s = f"{_e(s)} — fonte: {_e(p['fonte'])}"
    s += f'<br><progress value="{p["concluido"]}" max="{total}">{pct}%</progress>'
    ch = [
        f"<li>{_e(c['nome'])}: {c['concluido']} de {c['concluido'] + c['pendente']}</li>"
        for c in p.get("changes_ativas", []) + p.get("features", [])
    ]
    extra = []
    if p.get("changes_arquivadas"):
        extra.append(f"{p['changes_arquivadas']} changes arquivadas")
    if p.get("specs"):
        extra.append(f"{p['specs']} specs")
    if extra:
        ch.append(f"<li>{', '.join(extra)}</li>")
    return s + (f"<ul>{''.join(ch)}</ul>" if ch else "")


def _linha_projeto(p):
    g = p["git"]
    if g is None:
        branch = alt = t.SEM_GIT
    else:
        branch = _e(g["branch"])
        alt = f"{g['sujo']} não commitadas" if g["sujo"] else t.LIMPO
        if g["a_frente"] > 0:
            alt += f", {g['a_frente']} à frente"
    cel = _progresso(p["progresso"])
    return (
        f'<tr id="projeto-{_e(slug(p["id"]))}"><th scope="row">{_e(p["nome"])}</th>'
        f"<td>{_e(p['descricao'] or '')}</td><td>{branch}</td><td>{alt}</td><td>{cel}</td>"
        f"<td>{_quando(p['atividade'])}</td></tr>"
    )


def _tabela(legenda, colunas, linhas):
    cab = "".join(f'<th scope="col">{c}</th>' for c in colunas)
    return (
        f'<div class="rolagem"><table><caption>{_e(legenda)}</caption><thead><tr>{cab}</tr></thead>'
        f"<tbody>{''.join(linhas)}</tbody></table></div>"
    )


def _projetos(status):
    ps = [p for p in status.get("projetos", []) if not p.get("oculto")]
    h = [f'<section id="projetos" aria-labelledby="h-projetos"><h2 id="h-projetos">{t.SECAO_PROJETOS} ({len(ps)})</h2>']
    if ps:
        h.append(_tabela(t.LEGENDA_PROJETOS, t.COLUNAS_PROJETOS, [_linha_projeto(p) for p in ps]))
    else:
        h.append(f"<p>{t.VAZIO_PROJETOS}</p>")
    return "".join(h) + "</section>"


def _worktrees(status):
    h = [f'<section id="worktrees" aria-labelledby="h-worktrees"><h2 id="h-worktrees">{t.SECAO_WORKTREES}</h2>']
    wts = status.get("worktrees", {})
    if not wts:
        h.append(f"<p>{t.VAZIO_WORKTREES}</p>")
    for nome, r in wts.items():
        h.append(f"<h3>{_e(nome)}</h3>")
        if r.get("erro"):
            h.append(f"<p>{_e(r['erro'])}</p>")
            continue
        linhas = [
            f'<tr><th scope="row">{_e(i["pasta"])}</th><td>{_e(i["branch"])}</td>'
            f"<td>{_e(i['estado'])} — {_e(t.ESTADO_WORKTREE.get(i['estado'], i['estado']))}</td>"
            f"<td>{_e(i['orientacao'])}</td><td><code>{_e(i['comando'])}</code></td></tr>"
            for i in r["itens"]
        ]
        h.append(_tabela(t.LEGENDA_WORKTREES.format(nome=nome), t.COLUNAS_WORKTREES, linhas))
    return "".join(h) + "</section>"


def _quando_ou_traco(iso):
    return _quando(iso) or t.SEM_VALOR


def _rotinas(status):
    h = [f'<section id="rotinas" aria-labelledby="h-rotinas"><h2 id="h-rotinas">{t.SECAO_ROTINAS}</h2>']
    for origem, r in status["rotinas"].items():
        nome = t.ORIGEM_LOCAL if origem == "local" else origem
        h.append(f"<h3>{_e(nome)}</h3>")
        if r.get("erro"):
            h.append(f"<p>{_e(r['erro'])}</p>")
        if not r.get("itens"):
            if not r.get("erro"):
                h.append(f"<p>{t.VAZIO_ROTINAS}</p>")
            continue
        linhas = []
        for i in r["itens"]:
            res = _e(i["resultado"])
            res = f"<strong>{res}</strong>" if i["falhou"] else res
            linhas.append(
                f'<tr><th scope="row">{_e(i["nome"])}</th><td>{_e(i["agenda"] or t.SEM_VALOR)}</td>'
                f"<td>{_quando_ou_traco(i['ultima_execucao'])}</td><td>{_quando_ou_traco(i['proxima_execucao'])}</td>"
                f"<td>{res}</td><td><code>{_e(i['comando'])}</code></td></tr>"
            )
        h.append(
            _tabela(
                t.LEGENDA_ROTINAS_LOCAL if origem == "local" else t.LEGENDA_ROTINAS.format(nome=nome),
                t.COLUNAS_ROTINAS,
                linhas,
            )
        )
    return "".join(h) + "</section>"


def _quando_saldo(iso):
    """Data (registro manual) ou data e hora (API)."""
    if not iso:
        return t.SEM_VALOR
    texto = datetime.fromisoformat(iso).strftime("%d/%m/%Y") if len(iso) == 10 else _data(iso)
    return f'<time datetime="{_e(iso)}">{_e(texto)}</time>'


def _previsao(nome, s, gerado, urgentes):
    dias = s["dias_restantes"]
    if dias is None:
        return t.SEM_VALOR
    if dias <= 0:
        return f"<strong>{t.PREVISAO_ESGOTADO}</strong>"
    n = max(1, round(dias))
    texto = t.PREVISAO_ACABA.format(n=f"{n} dia" + ("" if n == 1 else "s"))
    try:
        quando = datetime.fromisoformat(gerado).date() + timedelta(days=round(dias))
        texto += f" ({quando.strftime('%d/%m/%Y')})"
    except ValueError:
        pass
    texto = _e(texto)
    return f"<strong>{texto}</strong>" if chave("saldo-acaba", nome) in urgentes else texto


def _saldos(status):
    h = [f'<section id="saldos" aria-labelledby="h-saldos"><h2 id="h-saldos">{t.SECAO_SALDOS}</h2>']
    urgentes = {a["chave"] for a in status.get("acoes", []) if a.get("origem") == "saldos"}
    linhas = []
    for nome, s in status["saldos"].items():
        origem = t.ORIGEM_API.format(provedor=s["provedor"]) if s["origem"] == "api" else t.ORIGEM_MANUAL
        cabeca = f'<tr><th scope="row">{_e(nome)}</th><td>{_e(origem)}</td>'
        if s["erro"]:
            vazios = f"<td>{t.SEM_VALOR}</td>" * 3  # gasto, consumo, previsão; a última é "atualizado em"
            linhas.append(
                f"{cabeca}<td>{_e(t.ERRO_SALDO.format(erro=s['erro']))}</td>{vazios}<td>{t.SEM_VALOR}</td></tr>"
            )
            continue

        def valor(v, m=s["moeda"]):
            return t.SEM_VALOR if v is None else _e(valor_pt(v, m))

        linhas.append(
            f"{cabeca}<td>{valor(s['saldo'])}</td><td>{valor(s['gasto_30d'])}</td><td>{valor(s['consumo_dia'])}</td>"
            f"<td>{_previsao(nome, s, status.get('gerado_em', ''), urgentes)}</td>"
            f"<td>{_quando_saldo(s['atualizado_em'])}</td></tr>"
        )
        if s["aviso"]:
            linhas[-1] = linhas[-1].replace("</th>", f" <small>({_e(s['aviso'])})</small></th>", 1)
    if linhas:
        h.append(_tabela(t.LEGENDA_SALDOS, t.COLUNAS_SALDOS, linhas))
    h.append(f"<p>{t.AVISO_SALDOS}</p>")
    return "".join(h) + "</section>"


def _ocultos(status):
    li = "".join(f"<li><code>{_e(i)}</code></li>" for i in status["ocultos"])
    return (
        f'<section id="ocultos" aria-labelledby="h-ocultos"><h2 id="h-ocultos">{t.SECAO_OCULTOS}</h2>'
        f"<p>{t.OCULTOS_INTRO} <code>{_e(t.CMD_REEXIBIR)}</code></p><ul>{li}</ul></section>"
    )


def _fontes(status):
    li = []
    for n, v in status.get("fontes", {}).items():
        li.append(f"<li>{_e(n)}: ok</li>" if v == "ok" else f"<li>{_e(n)}: erro — {_e(v['erro'])}</li>")
    return (
        f'<section id="fontes" aria-labelledby="h-fontes"><h2 id="h-fontes">{t.SECAO_FONTES}</h2>'
        f"<ul>{''.join(li)}</ul></section>"
    )


def gerar(status):
    ids = {p["id"] for p in status.get("projetos", []) if not p.get("oculto")}
    gerado = status.get("gerado_em", "")
    topo = (
        f'<p class="mut">Gerado em <time datetime="{_e(gerado)}">{_e(_data(gerado))}</time> · '
        f"versão {_e(status.get('lampiao', ''))} · coleta em {_e(status.get('duracao_s', 0))} s</p>"
    )
    tem_rotinas = "rotinas" in status
    rot = _rotinas(status) if tem_rotinas else ""
    tem_saldos = "saldos" in status
    sal = _saldos(status) if tem_saldos else ""
    tem_ocultos = bool(status.get("ocultos"))
    ocu = _ocultos(status) if tem_ocultos else ""
    secoes = (
        ("acoes", t.SECAO_ACOES),
        ("projetos", t.SECAO_PROJETOS),
        ("worktrees", t.SECAO_WORKTREES),
        *((("rotinas", t.SECAO_ROTINAS),) if tem_rotinas else ()),
        *((("saldos", t.SECAO_SALDOS),) if tem_saldos else ()),
        *((("ocultos", t.SECAO_OCULTOS),) if tem_ocultos else ()),
        ("fontes", t.SECAO_FONTES),
    )
    nav = "".join(f'<li><a href="#{i}">{r}</a></li>' for i, r in secoes)
    return (
        '<!DOCTYPE html>\n<html lang="pt-BR"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{t.TITULO_PAGINA}</title><style>{CSS}</style></head><body>"
        f'<a class="pular" href="#conteudo">{t.PULAR}</a>'
        f"<header><h1>Lampião</h1>{topo}</header>"
        f'<nav aria-label="{t.NAV}"><ul>{nav}</ul></nav>'
        f'<main id="conteudo">{_acoes(status, ids)}{_projetos(status)}{_worktrees(status)}{rot}{sal}{ocu}'
        f"{_fontes(status)}</main>"
        f'<footer><p>{t.RODAPE} <a href="https://github.com/estudio-max/lampiao">github.com/estudio-max/lampiao</a>'
        "</p></footer>"
        "</body></html>\n"
    )


def gravar(html, saida):
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    tmp = saida.with_name(f"{saida.name}.{os.getpid()}.tmp")
    try:
        tmp.write_text(html, encoding="utf-8")
        os.replace(tmp, saida)
    finally:
        tmp.unlink(missing_ok=True)
