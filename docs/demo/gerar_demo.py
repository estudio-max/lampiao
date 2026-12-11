"""Screenshots do README a partir de projetos FICTÍCIOS (nunca dos projetos reais de ninguém).

Uso: PYTHONPATH=. python docs/demo/gerar_demo.py            -> docs/demo/status.json e docs/demo/painel.html
     PYTHONPATH=. python docs/demo/gerar_demo.py --fotos    -> também as imagens em docs/img/ (Edge ou Chrome headless)
     com --idioma en: dados e textos em inglês, em docs/demo/en/ e docs/img/en/ (só as 4 imagens do README.en.md)
As ações saem das regras reais (acoes.derivar), não são escritas à mão.
"""

import base64
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

from lampiao import __version__, acoes, bandeja, idioma, painel, sanear, textos

EN = textos.normalizar(idioma.da_linha(sys.argv) or "pt-BR") == "en"
textos.usar("en" if EN else "pt-BR")


def L(pt, en):
    return en if EN else pt


H = "/home/ana/projetos"


def proj(id_, tipo, descricao, git, progresso, atividade, worktree_de=None):
    return {
        "id": id_,
        "nome": id_,
        "pasta": f"{H}/{id_}",
        "git": git,
        "tipo": tipo,
        "descricao": descricao,
        "atividade": atividade,
        "worktree_de": worktree_de,
        "copia": False,
        "ci": git is not None,
        "progresso": progresso,
    }


def g(branch, sujo=0, a_frente=0):
    return {"branch": branch, "ultimo_commit": "2026-12-10T18:20:00-03:00", "sujo": sujo, "a_frente": a_frente}


def p(c, pe, b=0, fonte="STEPS.md", **extra):
    return {"concluido": c, "pendente": pe, "bloqueado": b, "fonte": fonte, **extra}


def wt(pasta, branch, estado, sujo=0, principal=False):
    caminho = f"{H}/{pasta}"
    comando, orientacao = {
        "P": (f'git -C "{caminho}" status', textos.WT_ORIENT_P),
        "A": (f'git -C "{caminho}" status', textos.WT_ORIENT_A),
        "B": (f'git -C "{caminho}" push -u origin {branch}', textos.WT_ORIENT_B),
        "C": (f'git worktree remove "{caminho}"', textos.WT_ORIENT_C),
    }[estado]
    return {
        "pasta": pasta,
        "caminho": caminho,
        "branch": branch,
        "estado": estado,
        "sujo": sujo,
        "comando": comando,
        "orientacao": orientacao,
        "principal": principal,
    }


status = {
    "versao": 2,
    "gerado_em": "2026-12-11T09:30:00-03:00",
    "lampiao": __version__,
    "idioma": textos.IDIOMA,
    "duracao_s": 4.2,
    "fontes": {"projetos": "ok", "progresso": "ok", "worktrees": "ok", "rotinas": "ok", "saldos": "ok"},
    "projetos": [
        proj(
            "loja-online",
            "node",
            L(
                "Loja virtual de cerâmica artesanal, com catálogo, carrinho e pagamento.",
                "Online store for handmade ceramics, with catalog, cart and checkout.",
            ),
            g("main", sujo=27),
            p(14, 6),
            "2026-12-11T08:55:00-03:00",
        ),
        proj(
            "app-financas",
            "android",
            L(
                "Aplicativo de controle de gastos da família, com metas por categoria.",
                "Family expense tracking app, with budgets per category.",
            ),
            g("main", a_frente=2),
            p(
                9,
                0,
                fonte="openspec",
                changes_ativas=[{"nome": "exportar-csv", "concluido": 9, "pendente": 0}],
                changes_arquivadas=4,
                specs=6,
            ),
            "2026-12-10T21:10:00-03:00",
        ),
        proj(
            "api-pagamentos",
            "python",
            L(
                "Serviço que concilia pagamentos e emite recibos.",
                "Service that reconciles payments and issues receipts.",
            ),
            g("main"),
            p(31, 9, b=2),
            "2026-12-11T07:40:00-03:00",
        ),
        proj(
            "api-pagamentos-pix",
            "python",
            None,
            g("feat/pix", sujo=5),
            None,
            "2026-12-11T07:38:00-03:00",
            worktree_de="api-pagamentos",
        ),
        proj(
            "site-pessoal",
            "site",
            L("Portfólio e blog pessoal.", "Portfolio and personal blog."),
            g("main"),
            p(12, 0, fonte="TODO.md"),
            "2026-11-28T16:00:00-03:00",
        ),
        proj(
            "estudos-ml",
            "docs",
            L(
                "Anotações e cadernos de estudo de aprendizado de máquina.",
                "Machine learning study notes and notebooks.",
            ),
            None,
            p(3, 7, fonte="speckit", features=[{"nome": "001-regressao", "concluido": 3, "pendente": 7}]),
            "2026-12-05T10:00:00-03:00",
        ),
    ],
    "worktrees": {
        "api-pagamentos": {
            "base": "origin/main",
            "erro": None,
            "itens": [
                wt("api-pagamentos", "main", "P", principal=True),
                wt("api-pagamentos-pix", "feat/pix", "A", sujo=5),
                wt("api-pagamentos-recibos", "feat/recibos", "B"),
                wt("api-pagamentos-logs", "fix/logs", "C"),
            ],
        }
    },
    "rotinas": {
        "local": {
            "erro": None,
            "itens": [
                {
                    "nome": L("Backup noturno dos projetos", "Nightly project backup"),
                    "agenda": None,
                    "comando": f"pythonw.exe {H}/ferramentas/backup.py",
                    "ultima_execucao": "2026-12-11T03:00:00-03:00",
                    "proxima_execucao": "2026-12-12T03:00:00-03:00",
                    "resultado": textos.ROT_FALHOU.format(codigo="0x1"),
                    "falhou": True,
                },
                {
                    "nome": "Lampião",
                    "agenda": None,
                    "comando": "pythonw.exe -m lampiao atualizar",
                    "ultima_execucao": "2026-12-11T09:30:00-03:00",
                    "proxima_execucao": "2026-12-11T10:30:00-03:00",
                    "resultado": textos.ROT_OK,
                    "falhou": False,
                },
            ],
        }
    },
    "saldos": {
        "DeepSeek": {
            "origem": "manual",
            "provedor": None,
            "erro": None,
            "moeda": "USD",
            "saldo": 6.4,
            "gasto_30d": None,
            "consumo_dia": 1.6,
            "dias_restantes": 4.0,
            "atualizado_em": "2026-12-10",
            "aviso": None,
        },
        "Anthropic (org)": {
            "origem": "api",
            "provedor": "anthropic",
            "erro": None,
            "moeda": "USD",
            "saldo": None,
            "gasto_30d": 182.4,
            "consumo_dia": 6.08,
            "dias_restantes": None,
            "atualizado_em": "2026-12-11T09:30:00-03:00",
            "aviso": None,
        },
        "Mistral": {
            "origem": "manual",
            "provedor": None,
            "erro": None,
            "moeda": "EUR",
            "saldo": 0.8,
            "gasto_30d": None,
            "consumo_dia": 1.1,
            "dias_restantes": -0.5,
            "atualizado_em": "2026-12-09",
            "aviso": None,
        },
        "OpenRouter": {
            "origem": "api",
            "provedor": "openrouter",
            "erro": None,
            "moeda": "USD",
            "saldo": 42.0,
            "gasto_30d": None,
            "consumo_dia": 0.9,
            "dias_restantes": 46.7,
            "atualizado_em": "2026-12-11T09:30:00-03:00",
            "aviso": None,
        },
    },
}
status["acoes"] = acoes.derivar(status, {"saldos": {"alerta_dias": 7}})
sanear.verificar_status(status)
DEMO = Path(__file__).parent / ("en" if EN else "")
IMG = Path(__file__).parent.parent / "img" / ("en" if EN else "")
NAVEGADORES = (
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "msedge",
    "google-chrome",
    "chromium",
)


def recorte(html, secoes):
    """Cópia do painel mostrando só `secoes` (o headless não rola até âncoras; as seções ficam idênticas)."""
    sel = ",".join(f"#{x}" for x in secoes)
    return html.replace(
        "</head>",
        f"<style>.barra,.pular,footer,main>section:not({sel}){{display:none}}"
        f"main{{display:block}}main>section{{margin-bottom:1.25rem}}body{{padding-bottom:1.25rem}}</style></head>",
    )


def pagina_bandeja(status):
    """Ícones como a bandeja os desenha (bandeja.desenhar) com a dica que ela mostra (bandeja.resumo) e o menu."""

    hora = datetime(2026, 12, 11, 9, 30)
    so = lambda grav: {"acoes": [a for a in status["acoes"] if a["gravidade"] in grav]}  # noqa: E731
    casos = [
        bandeja.resumo(status, agora=hora),
        bandeja.resumo(so(("aviso", "info")), agora=hora),
        bandeja.resumo(so(("info",)), agora=hora),
        bandeja.resumo({"acoes": []}, agora=hora),
        bandeja.resumo(None, erro="status.json não encontrado"),
    ]

    def png(r, tam):
        buf = io.BytesIO()
        bandeja.desenhar(r["nivel"], r["total"], tam).save(buf, "PNG")
        return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

    linhas = "".join(
        f'<tr><td><img src="{png(r, 64)}" width="32" height="32" alt=""></td>'
        f'<td><img src="{png(r, 64)}" width="16" height="16" alt=""></td><td>{r["titulo"]}</td></tr>'
        for r in casos
    )
    menu = "".join(
        f"<li{' class=padrao' if i == 0 else ''}>{t}</li>"
        for i, t in enumerate((textos.BANDEJA_ABRIR, textos.BANDEJA_ATUALIZAR, "-", textos.BANDEJA_SAIR))
    ).replace("<li>-</li>", "<li class=sep></li>")
    return f"""<!DOCTYPE html><html lang="pt-BR"><meta charset="utf-8"><style>
body{{font:15px "Segoe UI",system-ui,sans-serif;margin:24px;color:#1b1b1b;background:#fff;
display:flex;gap:40px;align-items:flex-start}}
h2{{font-size:17px;margin:0 0 12px}} table{{border-collapse:collapse}}
td{{padding:8px 12px 8px 0;vertical-align:middle}}
td:first-child img,td:nth-child(2) img{{image-rendering:auto;display:block}}
ul{{list-style:none;margin:0;padding:6px;border:1px solid #ccc;border-radius:8px;
box-shadow:0 4px 14px #0002;width:190px}}
li{{padding:7px 12px;border-radius:4px}} li.padrao{{font-weight:600}}
li.sep{{padding:0;margin:4px 0;border-top:1px solid #ddd}}
</style><section><h2>Ícone e dica, por situação</h2><table>{linhas}</table></section>
<section><h2>Menu (botão direito)</h2><ul>{menu}</ul></section></html>"""


def fotos(html):
    nav = next((n for n in NAVEGADORES if Path(n).is_file() or shutil.which(n)), None)
    if not nav:
        sys.exit("Edge ou Chrome não encontrado.")
    paginas = {
        "painel.html": html,
        "painel-projetos.html": recorte(html, ["projetos"]),
        "painel-saldos.html": recorte(html, ["rotinas", "saldos"]),
        "painel-sem-css.html": re.sub(
            r"<style>.*?</style>", "", painel.gerar(status, js=False), flags=re.S
        ),  # JS e CSS desligados
        "bandeja.html": "" if EN else pagina_bandeja(status),
    }
    # (página, tema 1=claro 0=escuro, largura x altura, imagem). A mesa é sempre escura. Celular fica de fora: no
    # Windows o headless impõe largura mínima de janela e corta o painel, o que não acontece num celular de verdade.
    quadros = [
        ("painel.html", 0, "1600,1000", "capa.png"),
        ("painel.html?abrir=loja-online", 0, "1600,1000", "janela.png"),
        ("painel-projetos.html", 0, "1280,1000", "projetos.png"),
        ("painel-saldos.html", 0, "1280,880", "saldos.png"),
        ("painel-sem-css.html", 1, "900,1100", "sem-css.png"),
        ("bandeja.html", 1, "700,320", "bandeja.png"),
    ]
    if EN:  # o README.en.md usa só estas quatro; sem-css e bandeja ficam só em português
        quadros = [q for q in quadros if q[3] in ("capa.png", "janela.png", "projetos.png", "saldos.png")]
    IMG.mkdir(parents=True, exist_ok=True)
    for velho in ("acoes-claro", "acoes-escuro", "projetos-claro", "saldos-claro"):
        (IMG / f"{velho}.png").unlink(missing_ok=True)
    # Pasta temporária que não é apagada ao sair: o Edge devolve o controle antes de terminar de ler a página.
    tmp = tempfile.mkdtemp(prefix="lampiao-fotos-")
    if True:  # noqa: SIM108
        for nome, texto in paginas.items():
            Path(tmp, nome).write_text(texto, encoding="utf-8")
        for i, (pagina, tema, tam, img) in enumerate(quadros):
            arquivo, _, consulta = pagina.partition("?")
            (IMG / img).unlink(missing_ok=True)
            subprocess.run(
                [
                    nav,
                    "--headless=new",
                    "--disable-gpu",
                    "--hide-scrollbars",
                    "--no-first-run",
                    f"--user-data-dir={Path(tmp, f'perfil{i}')}",
                    f"--blink-settings=preferredColorScheme={tema}",
                    "--virtual-time-budget=3000",  # deixa o painel.js rodar antes da captura
                    f"--window-size={tam}",
                    f"--screenshot={IMG / img}",
                    Path(tmp, arquivo).as_uri() + (f"?{consulta}" if consulta else ""),
                ],
                check=True,
                capture_output=True,
                timeout=120,
            )
            destino = IMG / img
            for _ in range(60):  # espera o arquivo aparecer
                if destino.is_file() and destino.stat().st_size:
                    break
                time.sleep(1)
            else:
                sys.exit(f"o navegador não gerou {destino}")
            print(f"-> {destino}")


DEMO.mkdir(exist_ok=True)
(DEMO / "status.json").write_text(json.dumps(status, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
html = painel.gerar(status)
(DEMO / "painel.html").write_text(html, encoding="utf-8")
print(f"{len(status['acoes'])} ações -> {DEMO / 'status.json'}")
if "--fotos" in sys.argv:
    fotos(html)
