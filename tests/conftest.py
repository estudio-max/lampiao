import shutil
import socket
import subprocess
from pathlib import Path

import pytest

from lampiao import textos

GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "init.defaultBranch=main"]

STEPS = """# STEPS

- [x] Passo um
- [x] Passo dois
- [ ] Passo três

| Passo | Status |
|---|---|
| Destravar a entrega | bloqueado |
"""


def git(pasta, *args):
    subprocess.run([*GIT, "-C", str(pasta), *args], check=True, capture_output=True, stdin=subprocess.DEVNULL)


def escrever(arq, texto):
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(texto, encoding="utf-8")


def cfg_para(raiz, **extra):
    """Configuração mínima equivalente a carregar() de um config.toml só com as raízes."""
    cfg = {
        "raizes": [Path(raiz)],
        "ignorar": ["node_modules", ".venv", "__pycache__"],
        "fontes": ["projetos", "progresso", "worktrees"],
        "progresso_ordem": ["openspec", "speckit", "taskmaster", "STEPS.md", "TODO.md", "TASKS.md"],
        "sufixos_copia": [],
        "projetos": {},
        "rotinas": {"locais": True, "filtro": [], "ssh": []},
        "saldos": {"alerta_dias": 7, "registro": None, "api": []},
    }
    cfg.update(extra)
    return cfg


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    """Nenhum teste acessa a rede: nem DNS nem conexão de socket."""

    def bloqueia(*_a, **_k):
        raise OSError("rede bloqueada nos testes")

    monkeypatch.setattr(socket, "getaddrinfo", bloqueia)
    monkeypatch.setattr(socket.socket, "connect", bloqueia)


@pytest.fixture(autouse=True)
def idioma_padrao(monkeypatch):
    """Cada teste começa (e termina) em português, sem LAMPIAO_IDIOMA no ambiente."""
    monkeypatch.delenv("LAMPIAO_IDIOMA", raising=False)
    textos.usar("pt-BR")
    yield
    textos.usar("pt-BR")


@pytest.fixture
def raiz(tmp_path):
    """Raiz de projetos fictícios: app-a, site-b, repo-c (+2 worktrees), e pastas ignoradas."""
    if shutil.which("git") is None:
        pytest.skip("git não encontrado")
    r = tmp_path / "projetos"
    app = r / "app-a"
    escrever(app / "README.md", "# App A\n\nAplicativo de exemplo para os testes do Lampião.\n")
    escrever(app / "STEPS.md", STEPS)
    git(app, "init", "-q")
    git(app, "add", ".")
    git(app, "commit", "-q", "-m", "inicial")
    escrever(app / "novo1.txt", "x")  # dois arquivos sujos
    escrever(app / "novo2.txt", "x")

    escrever(r / "site-b" / "index.html", "<p>x</p>")
    escrever(r / "site-b" / "TODO.md", "- [x] feito\n- [ ] a\n* [ ] b\n")

    repo = r / "repo-c"
    escrever(repo / "a.txt", "x")
    git(repo, "init", "-q")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "inicial")
    git(repo, "worktree", "add", "-q", "-b", "f/suja", str(r / "repo-c-suja"))
    git(repo, "worktree", "add", "-q", "-b", "f/limpa", str(r / "repo-c-limpa"))
    escrever(r / "repo-c-suja" / "sujeira.txt", "x")

    (r / "node_modules").mkdir()
    (r / ".oculta").mkdir()
    return r
