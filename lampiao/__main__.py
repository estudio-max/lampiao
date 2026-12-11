import argparse
import json
import sys
from importlib import resources
from pathlib import Path

from lampiao import __version__, coleta, config, painel, sanear


def _coletar(args):
    try:
        cfg = config.carregar(args.config)
    except config.ErroConfig as e:
        print(f"lampiao: {e}", file=sys.stderr)
        return 2
    status = coleta.montar(cfg)
    try:
        coleta.gravar(status, Path(args.saida))
    except ValueError as e:
        print(f"lampiao: verificação de segredos falhou, nada foi gravado ({e})", file=sys.stderr)
        return 3
    acoes = status["acoes"]
    criticas = sum(a["gravidade"] == "critica" for a in acoes)
    print(
        f"{len(status['projetos'])} projetos, {len(acoes)} ações ({criticas} críticas) "
        f"em {status['duracao_s']} s -> {args.saida}"
    )
    return 0


def _gerar(args):
    try:
        status = json.loads(Path(args.status).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        print(f"lampiao: não consegui ler o status ({args.status}): {e}", file=sys.stderr)
        return 4
    if not isinstance(status, dict) or status.get("versao") != 2:
        print("lampiao: o status não está no contrato v2 (versao deve ser 2)", file=sys.stderr)
        return 4
    try:
        sanear.verificar_status(status)
    except ValueError as e:
        print(f"lampiao: verificação de segredos falhou, nada foi gravado ({e})", file=sys.stderr)
        return 3
    try:
        html = painel.gerar(status)
    except (KeyError, TypeError, AttributeError) as e:
        print(f"lampiao: o status está incompleto ou malformado ({type(e).__name__}: {e})", file=sys.stderr)
        return 4
    painel.gravar(html, args.saida)
    print(f"painel gerado -> {args.saida}")
    return 0


def _exemplo_config(_args):
    texto = resources.files("lampiao").joinpath("config.exemplo.toml").read_text(encoding="utf-8")
    print(texto, end="")
    return 0


def main(argv=None):
    for f in (sys.stdout, sys.stderr):  # saída sempre UTF-8, mesmo redirecionada (o config.toml precisa ser UTF-8)
        try:
            f.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    p = argparse.ArgumentParser(prog="lampiao", description="Painel do que precisa de você nos seus projetos.")
    p.add_argument("--version", action="version", version=f"lampiao {__version__}")
    sub = p.add_subparsers(dest="comando")
    c = sub.add_parser("coletar", help="coleta o estado dos projetos e grava o status.json")
    c.add_argument("--config", help="caminho do config.toml")
    c.add_argument("--saida", default="status.json", help="arquivo de saída (padrão: status.json)")
    c.set_defaults(func=_coletar)
    g = sub.add_parser("gerar", help="gera o painel HTML estático a partir do status.json")
    g.add_argument("--status", default="status.json", help="status.json de entrada (padrão: status.json)")
    g.add_argument("--saida", default="painel.html", help="arquivo de saída (padrão: painel.html)")
    g.set_defaults(func=_gerar)
    e = sub.add_parser("exemplo-config", help="imprime um config.toml de exemplo comentado")
    e.set_defaults(func=_exemplo_config)
    args = p.parse_args(argv)
    if not hasattr(args, "func"):
        p.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
