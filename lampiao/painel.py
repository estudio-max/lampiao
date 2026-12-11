"""Painel HTML estático a partir do status (contrato v2). Função pura, sem recursos externos.

Sem JavaScript o painel está completo (Fase 9). A camada opcional da Fase 10 (`painel.js`, um único script inline com
CSP por hash) só melhora o que já está no HTML; `gerar(status, js=False)` devolve o painel sem ela.

Visual de área de trabalho só com CSS: a ordem do HTML é a ordem de leitura sem CSS; a posição na tela vem de
`grid-template-areas`, e o filtro e a dica dos ícones vêm de `:has()`, `:hover` e `:focus-within`.
"""

import base64
import hashlib
import json
import os
from datetime import datetime, timedelta
from html import escape
from importlib import resources
from pathlib import Path

from lampiao import textos as t
from lampiao.acoes import ORDEM, chave, pl, slug
from lampiao.acoes import valor as formatar_valor

DIAS_INATIVO = 30
URGENTE_DIAS = 3  # saldo que acaba em menos de 3 dias fica vermelho, mesmo fora do limiar de alerta

CSS = """
:root{color-scheme:dark;--fg:#edeef0;--mut:#aab1ba;--ac:#8cc2ff;--foco:#ffb454;--tb:3.25rem;
--vidro:rgba(20,21,26,.84);--vidro2:rgba(10,11,14,.55);--borda:rgba(255,255,255,.16);--bd:rgba(255,255,255,.14);
--crit:#ff5a66;--aviso:#f2c00b;--info:#5aa9ff;--ok:#4ade80;
--sombra:0 28px 60px rgba(0,0,0,.5),0 6px 16px rgba(0,0,0,.35)}
*,*::before,*::after{box-sizing:border-box}
html{background:#0a0b0d}
body{margin:0;min-height:100vh;color:var(--fg);padding:1.25rem 1.25rem calc(var(--tb) + 1.5rem);
font:400 .9375rem/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;
background:radial-gradient(60rem 38rem at 8% -6%,rgba(255,163,60,.30),transparent 62%),
radial-gradient(52rem 40rem at 104% 8%,rgba(34,70,160,.42),transparent 60%),
radial-gradient(56rem 36rem at 48% 112%,rgba(120,24,60,.40),transparent 62%),#0a0b0d;
background-attachment:fixed}
a{color:var(--ac)}
a:focus-visible,summary:focus-visible,input:focus-visible{outline:3px solid var(--foco);outline-offset:2px}
.pular{position:absolute;left:-999px}
.pular:focus{position:fixed;left:.75rem;top:.75rem;z-index:100;background:#000;color:#fff;padding:.5rem 1rem;border-radius:8px}
.so-leitor{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap;margin:0}
.rolagem{overflow-x:auto}
h1,h2,h3,h4{line-height:1.25}
h3{font-size:1rem;margin:1rem 0 .4rem}
h4{font-size:.95rem;margin:0 0 .35rem}
p{margin:0 0 .5rem}
p:last-child{margin-bottom:0}
.mut{color:var(--mut)}
code{font-family:ui-monospace,"Cascadia Mono",Consolas,monospace;word-break:break-all;font-size:.92em}
table{border-collapse:collapse;width:100%}
th,td{border:1px solid var(--bd);padding:.4rem .6rem;text-align:left;vertical-align:top}
caption{text-align:left;font-weight:600;padding:.4rem 0}
progress{width:100%;max-width:14rem;height:.6rem;accent-color:var(--ok)}
/* selos: texto sempre; a forma (círculo, losango, quadrado vazado, círculo com visto) vem do ::before */
.selo{display:inline-block;padding:.05rem .5rem;border-radius:5px;font-size:.78rem;font-weight:700;margin:0 .25rem .25rem 0;
letter-spacing:.02em;white-space:nowrap}
.selo::before{content:"";display:inline-block;width:.62em;height:.62em;margin-right:.4em;vertical-align:.02em;background:currentColor}
.selo-critica{background:#7a1424;color:#ffe3e6}.selo-critica::before{border-radius:50%}
.selo-aviso{background:#4d3a00;color:#ffe08a}.selo-aviso::before{transform:rotate(45deg) scale(.9)}
.selo-info{background:#0f3a66;color:#cfe6ff}.selo-info::before{background:none;border:2px solid currentColor}
.selo-ok{background:#0f4a2a;color:#c9f5d9}
.selo-ok::before{content:"\\2713";background:none;border:1.5px solid currentColor;border-radius:50%;width:1.3em;height:1.3em;
font-size:.62em;line-height:1.1;text-align:center}
.selo-neutro{background:#2b2e35;color:#e6e8ec}.selo-neutro::before{display:none}
/* barra de tarefas */
.barra{position:fixed;left:0;right:0;bottom:0;z-index:50;min-height:var(--tb);display:flex;align-items:center;gap:.75rem;
padding:.4rem 1rem;background:rgba(10,11,14,.93);border-top:1px solid var(--borda);
-webkit-backdrop-filter:blur(24px) saturate(1.5);backdrop-filter:blur(24px) saturate(1.5)}
.barra header{display:contents}
.barra h1{order:0;margin:0;font-size:1rem;display:flex;align-items:center;gap:.5rem;padding:.3rem .9rem .3rem .6rem;
border-radius:999px;background:linear-gradient(180deg,rgba(255,170,70,.28),rgba(255,170,70,.12));border:1px solid rgba(255,180,90,.5)}
.barra h1 svg{width:1.3rem;height:1.3rem}
.barra nav{order:1;flex:1 1 0;min-width:0;overflow-x:auto}
.barra nav ul{display:flex;gap:.35rem;list-style:none;margin:0;padding:0}
.barra nav a{display:block;padding:.3rem .75rem;border-radius:8px;color:var(--fg);text-decoration:none;white-space:nowrap;
background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.12)}
.barra nav a:hover{background:rgba(255,255,255,.16)}
.contadores{order:2;margin:0 0 0 auto;white-space:nowrap;display:flex;flex-wrap:wrap;align-items:center}
.contadores .selo{margin-bottom:0}
.mesa>li{min-width:0}
.mesa .selo{max-width:100%;white-space:normal;overflow-wrap:anywhere}
.barra header>.mut{order:3;margin:0;font-size:.78rem;line-height:1.25;max-width:19rem}
/* grade da área de trabalho: a ordem do HTML não muda, só as áreas */
main{display:grid;gap:1.25rem;max-width:105rem;margin:0 auto;grid-template-columns:minmax(0,1fr) 34rem;
grid-template-areas:". acoes" ". saldos" ". rotinas" ". ." "worktrees worktrees" "ocultos ocultos" "fontes fontes";
align-items:start}
/* #projetos ocupa as linhas 1 a 4 em subgrid: a mesa fica à esquerda ao lado das janelas e os detalhes embaixo, na faixa larga */
#projetos{grid-area:1/1/5/3;display:grid;grid-template-columns:subgrid;grid-template-rows:subgrid;pointer-events:none}
.mesa-caixa{grid-column:1;grid-row:1/4;position:relative;min-width:0;pointer-events:auto}
.detalhes{grid-column:1/3;grid-row:4;min-width:0;pointer-events:auto}
#acoes{grid-area:acoes}#saldos{grid-area:saldos}#rotinas{grid-area:rotinas}
#worktrees{grid-area:worktrees}#ocultos{grid-area:ocultos}#fontes{grid-area:fontes}
main>section,.detalhes,.mesa-caixa{min-width:0}
/* janela de vidro */
.janela{background:var(--vidro);border:1px solid var(--borda);border-radius:12px;box-shadow:var(--sombra);overflow:hidden;
-webkit-backdrop-filter:blur(30px) saturate(1.6);backdrop-filter:blur(30px) saturate(1.6)}
.titulo{display:flex;align-items:center;justify-content:space-between;gap:.5rem;padding:.55rem .9rem;
background:rgba(255,255,255,.06);border-bottom:1px solid var(--borda)}
.titulo h2{margin:0;font-size:.95rem}
.chip{padding:0 .55rem;border-radius:999px;background:rgba(255,255,255,.14);font-size:.78rem;font-weight:700}
.corpo{padding:.9rem}
.janela table{background:rgba(0,0,0,.18)}
.janela th{background:rgba(255,255,255,.05)}
/* cartões de ação */
.acao{margin:.6rem 0;padding:.65rem .9rem;border-radius:8px;background:rgba(255,255,255,.05);border:1px solid var(--bd);
border-left:5px solid var(--mut)}
.acao-critica{border-left-color:var(--crit)}.acao-aviso{border-left-color:var(--aviso)}.acao-info{border-left-color:var(--info)}
.resolver{background:rgba(0,0,0,.35);border-radius:6px;padding:.45rem .65rem}
.acao .mut{font-size:.82rem}
/* mesa de ícones */
.mesa-caixa>h2{margin:0 0 .5rem;font-size:1.05rem}
.filtros{display:flex;flex-wrap:wrap;gap:.35rem .5rem;border:0;padding:0;margin:0 0 .75rem}
.filtros legend{float:left;padding:0;margin:.3rem .5rem 0 0;font-weight:600}
.filtros label{display:inline-flex;align-items:center;gap:.35rem;padding:.25rem .7rem;border-radius:999px;cursor:pointer;
background:rgba(255,255,255,.07);border:1px solid rgba(255,255,255,.14)}
.filtros label:has(:checked){background:rgba(255,180,84,.22);border-color:rgba(255,180,84,.7)}
.mesa-caixa:has(#f-problema:checked) .mesa li:not(.tem-problema),
.mesa-caixa:has(#f-sujo:checked) .mesa li:not(.git-sujo),
.mesa-caixa:has(#f-inativo:checked) .mesa li:not(.inativo){display:none}
.mesa{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(9.5rem,1fr));gap:.5rem .25rem;
position:relative}
.mesa>li{display:flex;flex-direction:column;justify-content:flex-end;align-items:center;text-align:center;padding:.5rem .35rem;border-radius:12px;
border:1px solid transparent;transition:background .15s,box-shadow .15s}
.ico{transition:transform .15s}
.mesa>li>.estado{margin-bottom:auto}
.mesa>li:hover .ico,.mesa>li:focus-within .ico{transform:translateY(-3px)}
.mesa>li:hover,.mesa>li:focus-within{background:rgba(255,255,255,.07);border-color:var(--borda);
box-shadow:0 8px 22px rgba(0,0,0,.4),0 0 24px rgba(255,170,70,.18)}
.ico{position:relative;width:5.25rem;height:5.25rem;border-radius:26px;display:grid;place-items:center;padding:6px;
background:rgba(255,255,255,.12)}
.ico.sem-anel{background:none;border:2px dashed rgba(255,255,255,.45);padding:4px}
.ico.com-anel{background:conic-gradient(#4ade80 calc(var(--p)*1%),rgba(255,255,255,.14) 0)}
.ico.vazio{background:none}
.ladrilho{position:relative;width:100%;height:100%;border-radius:20px;display:grid;place-items:center;overflow:hidden;
box-shadow:inset 0 1px 0 rgba(255,255,255,.35),0 4px 10px rgba(0,0,0,.4)}
.ladrilho svg{width:2.4rem;height:2.4rem;fill:none;stroke:#fff;stroke-width:2.4;stroke-linecap:round;stroke-linejoin:round}
.t-python{background:linear-gradient(145deg,#3b82f6,#1e3a8a)}.t-node{background:linear-gradient(145deg,#22c55e,#14532d)}
.t-php{background:linear-gradient(145deg,#a78bfa,#4c1d95)}.t-android{background:linear-gradient(145deg,#14b8a6,#134e4a)}
.t-site{background:linear-gradient(145deg,#f59e0b,#92400e)}.t-docs{background:linear-gradient(145deg,#94a3b8,#334155)}
.t-pasta{background:linear-gradient(145deg,#d6a24a,#6b4a12)}
.inativo .ladrilho{filter:saturate(.15) brightness(.8)}
.zzz{position:absolute;right:.1rem;top:-.55rem;font-size:.75rem;font-weight:700;color:var(--mut);letter-spacing:.05em;z-index:2}
.bolinha{position:absolute;right:-.45rem;top:-.45rem;width:1.7rem;height:1.7rem;display:grid;place-items:center;
font-size:.8rem;font-weight:800;line-height:1;z-index:2}
.b-critica{background:var(--crit);color:#1a0003;border-radius:50%}
.b-aviso{background:var(--aviso);color:#2b2000;clip-path:polygon(50% 0,100% 50%,50% 100%,0 50%);width:1.9rem;height:1.9rem;right:-.6rem;top:-.6rem}
.b-info{background:#10233a;color:var(--info);border:3px solid var(--info)}
.b-ok{background:var(--ok);color:#022b12;border-radius:50%}
.engrenagem{position:absolute;left:.2rem;bottom:.2rem;width:1.15rem;height:1.15rem;fill:none;stroke:#fff;stroke-width:2;opacity:.9;z-index:2}
.calor{position:absolute;left:-.2rem;top:-.2rem;width:.8rem;height:.8rem;border-radius:50%;background:#ff7a1a;
box-shadow:0 0 10px 3px rgba(255,122,26,.7);z-index:2}
.fita{position:absolute;left:-1.9rem;top:.55rem;width:6rem;transform:rotate(-45deg);background:#f2c00b;color:#2b2000;
font-size:.6rem;font-weight:800;letter-spacing:.06em;text-align:center;z-index:2}
.nome{margin-top:.45rem;font-weight:600;word-break:break-word}
.nome a{color:var(--fg)}
.estado{margin-top:.25rem}
.dica{position:absolute;left:50%;transform:translate(-50%,100%);width:min(24rem,96%);z-index:40;text-align:left;padding:.75rem .9rem;
background:rgba(12,13,17,.97);border:1px solid var(--borda);border-radius:12px;box-shadow:var(--sombra);font-size:.85rem;
opacity:0;pointer-events:none;transition:opacity .12s}
.dica p{margin:0 0 .4rem}
.dica-tipo{font-weight:700;color:var(--foco)}
.mesa>li:hover>.dica,.mesa>li:focus-within>.dica{opacity:1;pointer-events:auto}
.dica .resolver{margin-top:.4rem}
.detalhes{margin-top:.25rem}
.detalhes>h3{margin-top:0}
.detalhes .rolagem{background:var(--vidro);border:1px solid var(--borda);border-radius:12px;padding:.5rem}
.conta{margin:.6rem 0;padding:.65rem .9rem;border-radius:8px;background:rgba(255,255,255,.05);border:1px solid var(--bd)}
.conta{display:grid;grid-template-columns:auto 1fr;column-gap:1.25rem;align-items:center}
.conta h3,.conta p{grid-column:1/-1}
.conta h3{margin:0 0 .3rem}
.conta dl{margin:0;display:grid;grid-template-columns:max-content 1fr;gap:.15rem .9rem}
.conta dl div{display:contents}
.conta dt{color:var(--mut)}.conta dd{margin:0}
.medidor{position:relative;width:7rem;height:3.6rem;overflow:hidden;margin:.2rem 0 .4rem}
.medidor::before{content:"";position:absolute;left:0;top:0;width:7rem;height:7rem;border-radius:50%;
background:conic-gradient(from 270deg,var(--cor,#7b8490) calc(var(--d)*1.8deg),rgba(255,255,255,.14) 0 180deg,transparent 0);
-webkit-mask:radial-gradient(circle,transparent 54%,#000 55%);mask:radial-gradient(circle,transparent 54%,#000 55%)}
.m-critica{--cor:var(--crit)}.m-aviso{--cor:var(--aviso)}.m-ok{--cor:var(--ok)}
.erro-conta{color:#ffb3ba}
footer{max-width:105rem;margin:1.25rem auto 0;color:var(--mut)}
@media (max-width:1099px){
main{grid-template-columns:minmax(0,1fr);
grid-template-areas:"acoes" "projetos" "worktrees" "rotinas" "saldos" "ocultos" "fontes"}
#projetos{grid-area:projetos;display:block;pointer-events:auto}
.barra{flex-wrap:wrap;position:static}
.barra nav{order:5;flex-basis:100%}
body{padding-bottom:1rem}
}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{transition:none!important;animation:none!important}
.mesa>li:hover .ico,.mesa>li:focus-within .ico{transform:none}}
"""

# Só faz sentido com JavaScript: tudo atrás de html.js (o script troca sem-js por js na primeira instrução)
CSS_JS = """
html.js [hidden]{display:none!important}
html.js .jb{font:inherit;font-size:.85rem;color:var(--fg);background:rgba(255,255,255,.09);border:1px solid rgba(255,255,255,.22);
border-radius:8px;padding:.3rem .7rem;cursor:pointer;white-space:nowrap}
html.js .jb:hover{background:rgba(255,255,255,.18)}
html.js button:focus-visible,html.js .jan-flutuante:focus-visible,html.js .pop-ocultos:focus-visible,html.js [role=option][aria-selected=true]{outline:3px solid var(--foco);outline-offset:2px}
html.js .tb-js{order:4;display:flex;flex-wrap:wrap;align-items:center;gap:.4rem}
html.js .tb-janelas{display:flex;flex-wrap:wrap;gap:.35rem}
html.js .tb-min{max-width:11rem;overflow:hidden;text-overflow:ellipsis}
html.js .dados-antigos{margin:0}
html.js .btn-esconder{margin-top:.4rem;font-size:.75rem;padding:.1rem .5rem}
html.js .mesa>li{position:relative}
html.js .mesa .btn-esconder{position:absolute;top:.2rem;left:.2rem;margin:0;opacity:0;transition:opacity .15s}
html.js .mesa>li:hover .btn-esconder,html.js .mesa>li:focus-within .btn-esconder{opacity:1}
@media (hover:none){html.js .mesa .btn-esconder{opacity:1}}
html.js .mesa>li{user-select:none}
html.js .mesa>li.arrastando{opacity:.6;box-shadow:0 12px 28px rgba(0,0,0,.5);z-index:5}
html.js .mesa.em-arraste{cursor:grabbing}
html.js .mesa.em-arraste .dica{display:none}
html.js .filtros .jb{margin-left:auto}
html.js .jan-flutuante{position:fixed;z-index:60;display:flex;flex-direction:column;width:min(34rem,94vw);min-width:16rem;min-height:9rem;
max-height:calc(100vh - var(--tb) - .5rem);resize:both;overflow:hidden}
html.js .jan-flutuante.max{left:0!important;top:0!important;width:100vw!important;height:calc(100vh - var(--tb))!important;max-height:none;resize:none;border-radius:0}
html.js .jan-flutuante,html.js .busca,html.js .pop-ocultos{background:rgba(16,17,22,.97)}
html.js .jan-barra{cursor:grab;touch-action:none;user-select:none}
html.js .jan-barra h2{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
html.js .jan-botoes{display:flex;gap:.3rem;flex:none}
html.js .jan-corpo{overflow:auto;flex:1 1 auto;min-height:0}
html.js .jan-dica p{margin:0 0 .4rem}
html.js .jan-det{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:.25rem .9rem;margin:.75rem 0}
html.js .jan-det dt{color:var(--mut)}
html.js .jan-det dd{margin:0}
html.js .jan-flutuante.abrindo{animation:lamp-abre .16s ease-out}
html.js .jan-flutuante.saindo{animation:lamp-sai .14s ease-in forwards}
@keyframes lamp-abre{from{opacity:0;transform:translateY(8px) scale(.97)}to{opacity:1;transform:none}}
@keyframes lamp-sai{to{opacity:0;transform:translateY(12px) scale(.9)}}
html.js .busca-fundo{position:fixed;inset:0;z-index:9000;background:rgba(0,0,0,.55);display:flex;justify-content:center;align-items:flex-start;padding:12vh 1rem 1rem}
html.js .busca{width:min(36rem,100%);padding:.9rem;max-height:70vh;display:flex;flex-direction:column}
html.js .busca h2{margin:0 0 .5rem;font-size:1rem}
html.js .busca label{font-weight:600}
html.js .busca input{width:100%;font:inherit;padding:.55rem .7rem;margin-top:.25rem;color:var(--fg);background:rgba(0,0,0,.45);border:1px solid var(--borda);border-radius:8px}
html.js .busca-lista{list-style:none;margin:.5rem 0;padding:0;overflow:auto;min-height:0}
html.js .busca-lista li{display:flex;justify-content:space-between;gap:1rem;padding:.45rem .7rem;border-radius:8px;cursor:pointer}
html.js .busca-lista li[aria-selected=true]{background:rgba(255,180,84,.25)}
html.js .pop-ocultos{position:fixed;right:1rem;bottom:calc(var(--tb) + .75rem);z-index:8000;width:min(28rem,calc(100vw - 2rem));max-height:60vh;overflow:auto;padding:.9rem}
html.js .pop-ocultos h2{margin:0 0 .5rem;font-size:1rem}
html.js .lista-ocultos{margin:.5rem 0;padding-left:1.1rem}
html.js .lista-ocultos li{margin:.4rem 0}
@media (prefers-reduced-motion:reduce){html.js .jan-flutuante.abrindo,html.js .jan-flutuante.saindo{animation:none}}
"""

LAMPIAO_SVG = (
    '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="#ffc46b" stroke-width="1.8" stroke-linecap="round" '
    'stroke-linejoin="round"><path d="M12 2v2M9 4h6M8 7h8l1 3v6l-2 3H9l-2-3v-6z" fill="rgba(255,170,60,.35)"/>'
    '<path d="M10 22h4M12 11v4"/></svg>'
)
ENGRENAGEM_SVG = (
    '<svg class="engrenagem" width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="3.2"/>'
    '<path d="M12 2.5v3M12 18.5v3M2.5 12h3M18.5 12h3M5.3 5.3l2.1 2.1M16.6 16.6l2.1 2.1M5.3 18.7l2.1-2.1M16.6 7.4l2.1-2.1"/></svg>'
)
GLIFOS = {
    "python": "M12 7c-3 0-3 2-3 4v3c0 2-1 2-3 2 2 0 3 0 3 2v3c0 2 0 4 3 4M20 7c3 0 3 2 3 4v3c0 2 1 2 3 2-2 0-3 0-3 2v3c0 2 0 4-3 4",
    "node": "M11 10l-6 6 6 6M21 10l6 6-6 6M18 8l-4 16",
    "php": "M10 10l-6 6 6 6M22 10l6 6-6 6M14.5 13.5a1.8 1.8 0 1 1 2.6 1.6c-.8.5-1.1 1-1.1 2M16 21h.01",
    "android": "M10 4h12a2 2 0 0 1 2 2v20a2 2 0 0 1-2 2H10a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2zM14 24h4",
    "site": "M5 16a11 11 0 1 0 22 0 11 11 0 1 0-22 0M5 16h22M16 5c4 4 4 18 0 22M16 5c-4 4-4 18 0 22",
    "docs": "M9 4h10l5 5v19H9zM19 4v5h5M13 15h8M13 19h8M13 23h5",
    "pasta": "M4 9a2 2 0 0 1 2-2h6l3 3h11a2 2 0 0 1 2 2v13a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z",
}
GLIFO_BOLINHA = {"critica": "!", "aviso": "!", "info": "i", "ok": "✓"}


def _e(v):
    return escape(str(v), quote=True)


def _data(iso):
    try:
        return datetime.fromisoformat(iso).strftime(t.FORMATO_DATA_HORA)
    except (TypeError, ValueError):
        return str(iso)


def _quando(iso):
    return f'<time datetime="{_e(iso)}">{_e(_data(iso))}</time>' if iso else ""


def _ts(iso):
    try:
        return datetime.fromisoformat(iso)
    except (TypeError, ValueError):
        return None


def _idade(p, gerado):
    """Tempo desde a última atividade até `gerado_em`; None se algum dos dois não for uma data comparável."""
    a, g = _ts(p.get("atividade")), _ts(gerado)
    try:
        return g - a if a and g else None
    except TypeError:  # um com fuso e outro sem
        return None


def _janela(id_, titulo, corpo, chip=None):
    c = f'<span class="chip">{chip}</span>' if chip is not None else ""
    return (
        f'<section id="{id_}" class="janela" aria-labelledby="h-{id_}">'
        f'<div class="titulo"><h2 id="h-{id_}">{titulo}</h2>{c}</div><div class="corpo">{corpo}</div></section>'
    )


def _acoes(status, sl):
    acoes = status.get("acoes", [])
    h = []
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
                f'<article class="acao acao-{g}"><h4><span class="selo selo-{g}">{rot}</span> {_e(a["titulo"])}</h4>'
                f"<p>{_e(a['detalhe'])}</p>"
                f'<p class="resolver"><strong>{t.COMO_RESOLVER}</strong> {_e(a["como_resolver"])}</p>'
            )
            if a.get("projeto_id") in sl:
                h.append(f'<p><a href="#projeto-{_e(sl[a["projeto_id"]])}">{t.VER_PROJETO}</a></p>')
            cmd = _e(t.CMD_OCULTAR.format(chave=a["chave"]))
            h.append(f'<p class="mut">{t.PARA_OCULTAR} <code>{cmd}</code></p></article>')
    return _janela("acoes", t.SECAO_ACOES, "".join(h), len(acoes))


def _progresso(p):
    if p is None:
        return t.SEM_PROGRESSO
    total = p["concluido"] + p["pendente"] + p["bloqueado"]
    if total == 0:
        return t.SEM_PASSOS
    pct = round(100 * p["concluido"] / total)
    s = t.PROG_CONCLUIDOS.format(c=p["concluido"], total=total, pct=pct)
    if p["bloqueado"]:
        s += ", " + (t.CTX_BLOQUEADO_UM if p["bloqueado"] == 1 else t.CTX_BLOQUEADOS.format(n=p["bloqueado"]))
    s = t.PROG_FONTE.format(texto=_e(s), fonte=_e(p["fonte"]))
    s += f'<br><progress value="{p["concluido"]}" max="{total}">{pct}%</progress>'
    ch = [
        f"<li>{_e(t.PROG_CHANGE.format(nome=c['nome'], c=c['concluido'], total=c['concluido'] + c['pendente']))}</li>"
        for c in p.get("changes_ativas", []) + p.get("features", [])
    ]
    extra = []
    if p.get("changes_arquivadas"):
        extra.append(t.PROG_ARQUIVADAS.format(n=p["changes_arquivadas"]))
    if p.get("specs"):
        extra.append(t.PROG_SPECS.format(n=p["specs"]))
    if extra:
        ch.append(f"<li>{', '.join(extra)}</li>")
    return s + (f"<ul>{''.join(ch)}</ul>" if ch else "")


def _linha_projeto(p, s):
    g = p["git"]
    if g is None:
        branch = alt = t.SEM_GIT
    else:
        branch = _e(g["branch"])
        alt = t.DICA_GIT_SUJO.format(n=g["sujo"]) if g["sujo"] else t.LIMPO
        if g["a_frente"] > 0:
            alt += ", " + t.DICA_GIT_FRENTE.format(n=g["a_frente"])
    cel = _progresso(p["progresso"])
    return (
        f'<tr id="detalhe-{_e(s)}"><th scope="row">{_e(p["nome"])}</th>'
        f"<td>{_e(p['descricao'] or '')}</td><td>{branch}</td><td>{alt}</td><td>{cel}</td>"
        f"<td>{_quando(p['atividade'])}</td></tr>"
    )


def _tabela(legenda, colunas, linhas):
    cab = "".join(f'<th scope="col">{c}</th>' for c in colunas)
    return (
        f'<div class="rolagem"><table><caption>{_e(legenda)}</caption><thead><tr>{cab}</tr></thead>'
        f"<tbody>{''.join(linhas)}</tbody></table></div>"
    )


def _pior(acoes_do_projeto):
    return min((a["gravidade"] for a in acoes_do_projeto), key=ORDEM.get, default=None)


def _fatos(p, acs, gerado):
    """Tudo que o ícone, a dica e o filtro precisam saber de um projeto."""
    idade = _idade(p, gerado)
    g = p["git"]
    return {
        "pior": _pior(acs),
        "sujo": g["sujo"] if g else 0,
        "frente": g["a_frente"] if g else 0,
        "inativo": idade is not None and idade > timedelta(days=DIAS_INATIVO),
        "calor": idade is not None and timedelta(0) <= idade <= timedelta(hours=24),
    }


def _ordenar(ps, acoes, gerado):
    """Com problema primeiro (pior gravidade), depois atividade mais recente, depois nome; cópias por último."""
    por = {}
    for a in acoes:
        por.setdefault(a.get("projeto_id"), []).append(a)

    def ts(p):
        d = _ts(p.get("atividade"))
        return d.timestamp() if d else 0.0

    def chave_(p):
        pior = _pior(por.get(p["id"], []))
        return (bool(p.get("copia")), ORDEM.get(pior, 99), -ts(p), str(p["nome"]).lower())

    return sorted(ps, key=chave_), por


def _estado(p, f):
    """Selos de estado em texto: (classe, texto). OK só quando nada mais vale."""
    s = []
    if f["pior"] == "critica":
        s.append(("critica", t.ESTADO_ERRO))
    if f["pior"] == "aviso":
        s.append(("aviso", t.ESTADO_PENDENCIA))
    if f["sujo"]:
        s.append(("neutro", t.ESTADO_SUJO.format(n=f["sujo"])))
    if f["inativo"]:
        s.append(("neutro", t.ESTADO_INATIVO))
    if p["git"] is None:
        s.append(("neutro", t.ESTADO_SEM_GIT))
    if not s and f["pior"] != "info":
        s.append(("ok", t.ESTADO_OK))
    if f["pior"] == "info":
        s.append(("info", t.CONTADOR["info"]))
    return s


def _dica(p, f, acs):
    g = p["git"]
    explica = t.DICA_EXPLICA[f["pior"] or "ok"] + (f" {t.DICA_INATIVO}" if f["inativo"] else "")
    if g is None:
        git = t.SEM_GIT
    else:
        partes = [
            t.CTX_BRANCH.format(nome=_e(g["branch"])),
            t.DICA_GIT_SUJO.format(n=g["sujo"]) if g["sujo"] else t.LIMPO,
        ]
        if g["a_frente"] > 0:
            partes.append(t.DICA_GIT_FRENTE.format(n=g["a_frente"]))
        git = " · ".join(partes)
    pr = p["progresso"]
    total = pr["concluido"] + pr["pendente"] + pr["bloqueado"] if pr else 0
    if pr is None:
        prog = t.SEM_PROGRESSO
    elif total == 0:
        prog = t.SEM_PASSOS
    else:
        prog = (
            f"{_e(t.PROGRESSO_ANEL.format(c=pr['concluido'], total=total))} — {_e(pr['fonte'])}"
            f'<br><progress value="{pr["concluido"]}" max="{total}">{round(100 * pr["concluido"] / total)}%</progress>'
        )
    h = [
        f'<div class="dica"><p class="dica-tipo">{_e(t.TIPO_NOME.get(_glifo(p), t.TIPO_NOME["docs"]))}</p>',
        f"<p><strong>{t.DICA_O_QUE_E}</strong> {_e(p['descricao'] or t.DICA_SEM_DESCRICAO)}</p>",
        f"<p><strong>{t.DICA_ESTADO}</strong> {_e(explica)}</p>",
        f"<p><strong>{t.DICA_GIT}</strong> {git}</p>",
        f"<p><strong>{t.DICA_PROGRESSO}</strong> {prog}</p>",
    ]
    if acs:
        a = sorted(acs, key=lambda x: ORDEM[x["gravidade"]])[0]
        h.append(
            f"<p><strong>{t.DICA_ACAO}</strong> {_e(a['titulo'])}</p>"
            f'<p class="resolver"><strong>{t.COMO_RESOLVER}</strong> {_e(a["como_resolver"])}</p>'
        )
    return "".join(h) + "</div>"


def _glifo(p):
    if p["git"] is None:
        return "pasta"
    return p["tipo"] if p["tipo"] in GLIFOS else "docs"


def _leitor_acoes(pior, n):
    if pior is None:
        return t.LEITOR_OK
    return t.LEITOR_ACAO_UMA[pior] if n == 1 else t.LEITOR_ACAO_VARIAS[pior].format(n=n)


def _icone(p, s, f, acs):
    gl = _glifo(p)
    pr = p["progresso"]
    total = pr["concluido"] + pr["pendente"] + pr["bloqueado"] if pr else 0
    if pr is None:
        anel, estilo, leitor_prog = "sem-anel", "", t.LEITOR_SEM_ARQUIVO
    elif total:
        pct = round(100 * pr["concluido"] / total)
        anel, estilo = "com-anel", f' style="--p:{pct}"'
        leitor_prog = t.PROGRESSO_ANEL.format(c=pr["concluido"], total=total)
    else:
        anel, estilo, leitor_prog = "vazio", "", t.SEM_PASSOS
    classes = []
    if acs:
        classes.append("tem-problema")
    if f["sujo"]:
        classes.append("git-sujo")
    if f["inativo"]:
        classes.append("inativo")
    if p.get("copia"):
        classes.append("copia")
    b = f["pior"] or "ok"
    extra = (
        (f'{ENGRENAGEM_SVG}<span class="so-leitor">{t.LEITOR_CI}</span>' if p.get("ci") else "")
        + (
            f'<span class="calor" aria-hidden="true"></span><span class="so-leitor">{t.LEITOR_CALOR}</span>'
            if f["calor"]
            else ""
        )
        + ('<span class="zzz" aria-hidden="true">zzz</span>' if f["inativo"] else "")
    )
    fita = f'<span class="fita">{t.FITA_COPIA}</span>' if p.get("copia") else ""
    selos = "".join(f'<span class="selo selo-{c}">{_e(x)}</span>' for c, x in _estado(p, f))
    if f["frente"]:
        selos += f'<span class="selo selo-neutro">{t.SELO_FRENTE.format(n=f["frente"])}</span>'
    if p.get("worktree_de"):
        selos += f'<span class="selo selo-neutro">{_e(t.SELO_WORKTREE.format(nome=p["worktree_de"]))}</span>'
    if pr and pr["bloqueado"]:
        txt = t.SELO_BLOQUEADO_UM if pr["bloqueado"] == 1 else t.SELO_BLOQUEADOS.format(n=pr["bloqueado"])
        selos += f'<span class="selo selo-neutro">{txt}</span>'
    titulo = f' title="{_e(p["descricao"])}"' if p["descricao"] else ""
    return (
        f'<li id="projeto-{_e(s)}" class="{" ".join(classes)}"{titulo}>'
        f'<div class="ico {anel}"{estilo}><span class="ladrilho t-{gl}"><svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true" '
        f'class="glifo glifo-{gl}"><path d="{GLIFOS[gl]}"/></svg>{fita}</span>'
        f'<span class="bolinha b-{b}" aria-hidden="true">{GLIFO_BOLINHA[b]}</span>{extra}</div>'
        f'<span class="so-leitor">{_e(t.TIPO_NOME[gl])}. {_e(_leitor_acoes(f["pior"], len(acs)))}. {_e(leitor_prog)}</span>'
        f'<div class="nome"><a href="#detalhe-{_e(s)}">{_e(p["nome"])}</a></div>'
        f'<div class="estado">{selos}</div>{_dica(p, f, acs)}</li>'
    )


def _projetos(status, sl):
    ps = [p for p in status.get("projetos", []) if not p.get("oculto")]
    gerado = status.get("gerado_em", "")
    ps, por = _ordenar(ps, status.get("acoes", []), gerado)
    h = [
        f'<section id="projetos" aria-labelledby="h-projetos"><div class="mesa-caixa">'
        f'<h2 id="h-projetos">{t.SECAO_PROJETOS} ({len(ps)})</h2>'
    ]
    if not ps:
        return "".join(h) + f"<p>{t.VAZIO_PROJETOS}</p></div></section>"
    filtros = (
        ("todos", t.FILTRO_TODOS),
        ("problema", t.FILTRO_PROBLEMA),
        ("sujo", t.FILTRO_SUJO),
        ("inativo", t.FILTRO_INATIVO),
    )
    h.append(f'<fieldset class="filtros"><legend>{t.FILTRO_LEGENDA}</legend>')
    for i, (k, r) in enumerate(filtros):
        h.append(
            f'<label for="f-{k}"><input type="radio" name="filtro" id="f-{k}" value="{k}"'
            f"{' checked' if i == 0 else ''}>{r}</label>"
        )
    h.append('</fieldset><ul class="mesa">')
    for p in ps:
        acs = por.get(p["id"], [])
        h.append(_icone(p, sl[p["id"]], _fatos(p, acs, gerado), acs))
    h.append("</ul></div>")
    h.append(
        f'<div class="detalhes"><h3>{t.DETALHES}</h3>'
        + _tabela(t.LEGENDA_PROJETOS, t.COLUNAS_PROJETOS, [_linha_projeto(p, sl[p["id"]]) for p in ps])
        + "</div></section>"
    )
    return "".join(h)


def _worktrees(status):
    h = []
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
    return _janela("worktrees", t.SECAO_WORKTREES, "".join(h))


def _quando_ou_traco(iso):
    return _quando(iso) or t.SEM_VALOR


def _rotinas(status):
    h = []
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
            if i["falhou"]:
                res = f'<span class="selo selo-critica">{t.SELO_ERRO_ROTINA}</span> <strong>{res}</strong>'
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
    return _janela("rotinas", t.SECAO_ROTINAS, "".join(h))


def _quando_saldo(iso):
    """Data (registro manual) ou data e hora (API)."""
    if not iso:
        return t.SEM_VALOR
    texto = datetime.fromisoformat(iso).strftime(t.FORMATO_DATA) if len(iso) == 10 else _data(iso)
    return f'<time datetime="{_e(iso)}">{_e(texto)}</time>'


def _previsao(nome, s, gerado, urgentes):
    dias = s["dias_restantes"]
    if dias is None:
        return t.SEM_VALOR
    if dias <= 0:
        return f"<strong>{t.PREVISAO_ESGOTADO}</strong>"
    n = max(1, round(dias))
    texto = t.PREVISAO_ACABA.format(n=pl(n, t.DIA_UM, t.DIA_VARIOS))
    try:
        quando = datetime.fromisoformat(gerado).date() + timedelta(days=round(dias))
        texto += f" ({quando.strftime(t.FORMATO_DATA)})"
    except ValueError:
        pass
    texto = _e(texto)
    return f"<strong>{texto}</strong>" if chave("saldo-acaba", nome) in urgentes else texto


def _medidor(nome, s, urgentes):
    """(classe de cor, --d em %): dias restantes limitados a 30, em % do semicírculo."""
    dias = s["dias_restantes"]
    if s["erro"] or dias is None:
        return "m-nenhum", 0
    d = round(100 * min(max(dias, 0), 30) / 30)
    if dias < URGENTE_DIAS:
        return "m-critica", d
    return ("m-aviso" if chave("saldo-acaba", nome) in urgentes else "m-ok"), d


def _saldos(status):
    h = []
    urgentes = {a["chave"] for a in status.get("acoes", []) if a.get("origem") == "saldos"}
    for nome, s in status["saldos"].items():
        origem = t.ORIGEM_API.format(provedor=s["provedor"]) if s["origem"] == "api" else t.ORIGEM_MANUAL
        cls, d = _medidor(nome, s, urgentes)
        aviso = ""
        if s["erro"]:
            vals = [t.SEM_VALOR] * 5
            aviso = f'<p class="erro-conta">{_e(t.ERRO_SALDO.format(erro=s["erro"]))}</p>'
        else:

            def valor(v, m=s["moeda"]):
                return t.SEM_VALOR if v is None else _e(formatar_valor(v, m))

            vals = [
                valor(s["saldo"]),
                valor(s["gasto_30d"]),
                valor(s["consumo_dia"]),
                _previsao(nome, s, status.get("gerado_em", ""), urgentes),
                _quando_saldo(s["atualizado_em"]),
            ]
            if s["aviso"]:
                aviso = f'<p class="mut">({_e(s["aviso"])})</p>'
        dl = "".join(
            f"<div><dt>{c}</dt><dd>{v}</dd></div>" for c, v in zip(t.SALDO_CAMPOS, [_e(origem), *vals], strict=True)
        )
        h.append(
            f'<article class="conta"><h3>{_e(nome)}</h3><div class="medidor {cls}" style="--d:{d}" aria-hidden="true">'
            f"</div><dl>{dl}</dl>{aviso}</article>"
        )
    h.append(f"<p>{t.AVISO_SALDOS}</p>")
    return _janela("saldos", t.SECAO_SALDOS, "".join(h), len(status["saldos"]))


def _ocultos(status):
    li = "".join(f"<li><code>{_e(i)}</code></li>" for i in status["ocultos"])
    return _janela(
        "ocultos", t.SECAO_OCULTOS, f"<p>{t.OCULTOS_INTRO} <code>{_e(t.CMD_REEXIBIR)}</code></p><ul>{li}</ul>"
    )


def _fontes(status):
    li = []
    for n, v in status.get("fontes", {}).items():
        li.append(
            f"<li>{_e(t.FONTE_OK.format(nome=n))}</li>"
            if v == "ok"
            else f"<li>{_e(t.FONTE_ERRO.format(nome=n, erro=v['erro']))}</li>"
        )
    return _janela("fontes", t.SECAO_FONTES, f"<ul>{''.join(li)}</ul>")


def _slugs(ps):
    """id do projeto -> slug único na página (ids que só diferem em acento ou caixa ganham -2, -3...)."""
    vistos, sl = {}, {}
    for p in ps:
        s = slug(p["id"])
        vistos[s] = vistos.get(s, 0) + 1
        sl[p["id"]] = s if vistos[s] == 1 else f"{s}-{vistos[s]}"
    return sl


def _contadores(acoes):
    h = []
    for g in sorted(ORDEM, key=ORDEM.get):
        n = sum(1 for a in acoes if a["gravidade"] == g)
        if n:
            h.append(f'<span class="selo selo-{g}">{t.CONTADOR[g]} {n}</span>')
    return f'<p class="contadores">{" ".join(h) or t.BARRA_NADA}</p>'


def _script():
    """Conteúdo do painel.js com fim de linha LF (o navegador normaliza CRLF, então o hash vale nos dois casos)."""
    return resources.files("lampiao").joinpath("painel.js").read_text(encoding="utf-8").replace("\r\n", "\n")


def _camada_js():
    """(meta CSP, bloco JSON de textos, script) da camada opcional. O hash cobre só o script executável."""
    js = _script()
    hash_ = base64.b64encode(hashlib.sha256(js.encode("utf-8")).digest()).decode()
    csp = f"default-src 'none'; style-src 'unsafe-inline'; img-src data:; script-src 'sha256-{hash_}'"
    meta = f'<meta http-equiv="Content-Security-Policy" content="{csp}">'
    dados = json.dumps(t.JS, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return meta, f'<script type="application/json" id="lampiao-textos">{dados}</script>', f"<script>{js}</script>"


def gerar(status, js=True):
    sl = _slugs([p for p in status.get("projetos", []) if not p.get("oculto")])
    gerado = status.get("gerado_em", "")
    quando = f'<time datetime="{_e(gerado)}">{_e(_data(gerado))}</time>'
    topo = (
        '<p class="mut">'
        + t.TOPO_GERADO.format(
            quando=quando, versao=_e(status.get("lampiao", "")), duracao=_e(status.get("duracao_s", 0))
        )
        + "</p>"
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
    meta, dados, script = _camada_js() if js else ("", "", "")
    classe = ' class="sem-js"' if js else ""
    return (
        f'<!DOCTYPE html>\n<html lang="{t.LANG_HTML}"{classe}><head><meta charset="utf-8">{meta}'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{t.TITULO_PAGINA}</title><style>{CSS}{CSS_JS if js else ''}</style></head><body>"
        f'<a class="pular" href="#conteudo">{t.PULAR}</a>'
        f'<div class="barra"><header><h1>{LAMPIAO_SVG}Lampião</h1>{_contadores(status.get("acoes", []))}{topo}</header>'
        f'<nav aria-label="{t.NAV}"><ul>{nav}</ul></nav></div>'
        f'<main id="conteudo">{_acoes(status, sl)}{_projetos(status, sl)}{_worktrees(status)}{rot}{sal}{ocu}'
        f"{_fontes(status)}</main>"
        f'<footer><p>{t.RODAPE} <a href="https://github.com/estudio-max/lampiao">github.com/estudio-max/lampiao</a>'
        f"</p></footer>{dados}{script}"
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
