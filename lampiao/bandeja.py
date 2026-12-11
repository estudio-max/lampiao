"""Ícone na bandeja do sistema (extra `desktop`). Fora do núcleo: pystray e Pillow só entram dentro das funções."""

import argparse
import sys
import threading
import webbrowser
from datetime import datetime
from pathlib import Path

from lampiao import config, idioma, sanear, textos

MIN, MAX = 5, 1440
LIMITE_TITULO = 127  # limite da dica do ícone no Windows
NIVEIS = ("critica", "aviso", "info")
CORES = {
    "critica": (0x8A, 0x11, 0x11),
    "aviso": (0xFF, 0xD9, 0x66),
    "info": (0xD8, 0xE6, 0xF7),
    "ok": (0x1F, 0x7A, 0x3D),
    "erro": (0x6B, 0x6B, 0x6B),
}
CLAROS = ("aviso", "info")  # fundos claros: número escuro


def _erro_curto(erro):
    return " ".join(sanear.sanear(erro or textos.BANDEJA_ERRO_GENERICO).split())


def resumo(status, erro=None, agora=None):
    """Nível, total e dica do ícone a partir do status (ou do erro da atualização)."""
    if erro or status is None:
        msg = textos.BANDEJA_ERRO.format(msg=_erro_curto(erro))
        t = textos.BANDEJA_PREFIXO + msg
        if len(t) > LIMITE_TITULO:
            t = t[: LIMITE_TITULO - 1] + "…"
        return {"nivel": "erro", "total": 0, "titulo": t}
    acoes = status.get("acoes", [])
    hora = (agora or datetime.now()).strftime("%H:%M")
    if not acoes:
        return {"nivel": "ok", "total": 0, "titulo": f"{textos.BANDEJA_PREFIXO}{textos.BANDEJA_OK} · {hora}"}
    nivel = next(n for n in NIVEIS if any(a["gravidade"] == n for a in acoes))
    total = len(acoes)
    criticas = sum(a["gravidade"] == "critica" for a in acoes)
    txt = textos.BANDEJA_ALERTA_UM if total == 1 else textos.BANDEJA_ALERTA_VARIOS.format(n=total)
    if criticas:
        txt += (
            " ("
            + (textos.BANDEJA_CRITICO_UM if criticas == 1 else textos.BANDEJA_CRITICO_VARIOS.format(n=criticas))
            + ")"
        )
    return {"nivel": nivel, "total": total, "titulo": f"{textos.BANDEJA_PREFIXO}{txt} · {hora}"}


def chaves_criticas(status):
    return {a["chave"] for a in (status or {}).get("acoes", []) if a["gravidade"] == "critica"}


def novas_criticas(chaves_antes, status):
    """Ações críticas que não estavam em `chaves_antes`; na primeira coleta (None) não notifica nada."""
    if chaves_antes is None:
        return []
    return [a for a in status.get("acoes", []) if a["gravidade"] == "critica" and a["chave"] not in chaves_antes]


def desenhar(nivel, total, tamanho=64):
    """Ícone redondo na cor do nível, com o número de ações (9+ a partir de 10)."""
    from PIL import Image, ImageDraw, ImageFont

    img = Image.new("RGBA", (tamanho, tamanho), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((1, 1, tamanho - 2, tamanho - 2), fill=(*CORES[nivel], 255))
    if total > 0:
        txt = "9+" if total >= 10 else str(total)
        try:
            fonte = ImageFont.load_default(size=int(tamanho * 0.6))
        except TypeError:  # Pillow sem o parâmetro size (fonte bitmap pequena)
            fonte = ImageFont.load_default()
        x0, y0, x1, y1 = d.textbbox((0, 0), txt, font=fonte)
        pos = ((tamanho - (x1 - x0)) / 2 - x0, (tamanho - (y1 - y0)) / 2 - y0)
        cor = (0x20, 0x20, 0x20, 255) if nivel in CLAROS else (255, 255, 255, 255)
        d.text(pos, txt, fill=cor, font=fonte)
    return img


def _laco(icon, cfg_arquivo, pasta, minutos, acordar, parar, ocupado):
    from lampiao.__main__ import atualizar

    chaves = None
    while not parar.is_set():
        ocupado.set()
        icon.update_menu()
        try:
            rc, status, erro = atualizar(cfg_arquivo, pasta, imprimir=False)
            if rc:
                erro = erro or textos.BANDEJA_CODIGO.format(rc=rc)
        except Exception as e:  # nunca derruba o ícone
            status, erro = None, f"{type(e).__name__}: {e}"
        ocupado.clear()
        r = resumo(status, erro)
        icon.icon = desenhar(r["nivel"], r["total"])
        icon.title = r["titulo"]
        icon.update_menu()
        if status is not None and not erro:
            for a in novas_criticas(chaves, status):
                try:
                    icon.notify(a["titulo"], "Lampião")
                except Exception:  # nem todo backend notifica
                    pass
            chaves = chaves_criticas(status)
        acordar.wait(minutos * 60)
        acordar.clear()


def rodar(cfg_arquivo, pasta, minutos):
    import pystray

    pasta = Path(pasta)
    acordar, parar, ocupado = threading.Event(), threading.Event(), threading.Event()

    def abrir(_icon, _item):
        webbrowser.open((pasta / "painel.html").resolve().as_uri())

    def atualizar_agora(_icon, _item):
        acordar.set()

    def sair(icon, _item):
        parar.set()
        acordar.set()
        icon.stop()

    menu = pystray.Menu(
        pystray.MenuItem(textos.BANDEJA_ABRIR, abrir, default=True),
        pystray.MenuItem(textos.BANDEJA_ATUALIZAR, atualizar_agora, enabled=lambda _i: not ocupado.is_set()),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(textos.BANDEJA_SAIR, sair),
    )
    # até a primeira coleta terminar: cinza e "atualizando…" (não é erro)
    icon = pystray.Icon("lampiao", desenhar("erro", 0), textos.BANDEJA_PREFIXO + textos.BANDEJA_ATUALIZANDO, menu)

    def iniciar(icon):
        icon.visible = True
        threading.Thread(
            target=_laco, args=(icon, cfg_arquivo, pasta, minutos, acordar, parar, ocupado), daemon=True
        ).start()

    icon.run(iniciar)


def argumentos(p):
    p.add_argument("--config", help=textos.CLI_H_CONFIG)
    p.add_argument("--pasta", help=textos.CLI_H_PASTA)
    p.add_argument("--minutos", type=int, default=60, help=textos.BANDEJA_H_MINUTOS.format(min=MIN, max=MAX))


def executar(args):
    if not MIN <= args.minutos <= MAX:
        print(f"lampiao: {textos.CLI_MINUTOS_ERRO.format(min=MIN, max=MAX)}", file=sys.stderr)
        return 2
    try:
        config.carregar(args.config)
    except config.ErroConfig as e:
        print(f"lampiao: {e}", file=sys.stderr)
        return 2
    try:
        import PIL  # noqa: F401
        import pystray  # noqa: F401
    except ImportError:
        print(textos.BANDEJA_FALTA_DESKTOP, end="", file=sys.stderr)
        return 5
    pasta = Path(args.pasta) if args.pasta else config.caminho(args.config).parent
    rodar(args.config, pasta, args.minutos)
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    fixado, rc = idioma.preparar(argv)
    if rc:
        return rc
    p = argparse.ArgumentParser(prog="lampiao-bandeja", description=textos.BANDEJA_DESCRICAO)
    argumentos(p)
    p.add_argument("--idioma", default=argparse.SUPPRESS, help=textos.CLI_H_IDIOMA)
    args = p.parse_args(argv)
    idioma.aplicar_config(args.config, fixado)
    return executar(args)


if __name__ == "__main__":
    raise SystemExit(main())
