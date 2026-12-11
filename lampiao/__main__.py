import argparse

from lampiao import __version__


def main(argv=None):
    p = argparse.ArgumentParser(prog="lampiao", description="Painel do que precisa de você nos seus projetos.")
    p.add_argument("--version", action="version", version=f"lampiao {__version__}")
    p.parse_args(argv)
    p.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
