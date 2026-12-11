import pytest

from lampiao import config
from lampiao.config import ErroConfig


def toml(tmp_path, texto):
    arq = tmp_path / "c.toml"
    arq.write_text(texto, encoding="utf-8")
    return arq


def test_padroes(tmp_path):
    cfg = config.carregar(toml(tmp_path, 'raizes = ["~/projetos"]\n'))
    assert cfg["raizes"][0].name == "projetos" and "~" not in str(cfg["raizes"][0])
    assert cfg["ignorar"] == ["node_modules", ".venv", "__pycache__"]
    assert cfg["fontes"] == ["projetos", "progresso", "worktrees"]
    assert cfg["progresso_ordem"] == ["openspec", "speckit", "taskmaster", "STEPS.md", "TODO.md", "TASKS.md"]
    assert cfg["sufixos_copia"] == [] and cfg["projetos"] == {}


def test_rotinas_padroes_e_valores(tmp_path):
    cfg = config.carregar(toml(tmp_path, 'raizes = ["x"]\n'))
    assert cfg["rotinas"] == {"locais": True, "filtro": [], "ssh": []}
    assert "rotinas" not in cfg["fontes"]
    cfg = config.carregar(
        toml(
            tmp_path,
            'raizes = ["x"]\nfontes = ["rotinas"]\n[rotinas]\nlocais = false\nfiltro = ["bk"]\n'
            '[[rotinas.ssh]]\nnome = "srv"\ndestino = "u@h"\n',
        )
    )
    assert cfg["rotinas"] == {"locais": False, "filtro": ["bk"], "ssh": [{"nome": "srv", "destino": "u@h"}]}


def test_descricao_manual(tmp_path):
    cfg = config.carregar(toml(tmp_path, 'raizes = ["x"]\n[projetos.app-a]\ndescricao = "Texto manual aqui."\n'))
    assert cfg["projetos"] == {"app-a": {"descricao": "Texto manual aqui."}}


def test_ordem_de_busca_argumento_ambiente_padrao(tmp_path, monkeypatch):
    arg = toml(tmp_path, 'raizes = ["a"]\n')
    env = tmp_path / "env.toml"
    env.write_text('raizes = ["b"]\n', encoding="utf-8")
    monkeypatch.setenv("LAMPIAO_CONFIG", str(env))
    assert config.carregar(arg)["raizes"][0].name == "a"
    assert config.carregar(None)["raizes"][0].name == "b"
    monkeypatch.delenv("LAMPIAO_CONFIG")
    monkeypatch.setattr(config.Path, "home", lambda: tmp_path)
    with pytest.raises(ErroConfig, match="não encontrado"):
        config.carregar(None)
    padrao = tmp_path / ".config" / "lampiao" / "config.toml"
    padrao.parent.mkdir(parents=True)
    padrao.write_text('raizes = ["c"]\n', encoding="utf-8")
    assert config.carregar(None)["raizes"][0].name == "c"


@pytest.mark.parametrize(
    "texto,trecho",
    [
        ("raizes = [", "TOML inválido"),
        ("", "'raizes' é obrigatória"),
        ("raizes = []", "'raizes' é obrigatória"),
        ('raizes = "x"', "lista de textos"),
        ('raizes = ["x"]\nignorar = 3', "'ignorar'"),
        ('raizes = ["x"]\nfontes = ["projetos", "cron"]', "Fonte desconhecida"),
        ('raizes = ["x"]\nrotinas = 1', "'rotinas'"),
        ('raizes = ["x"]\n[rotinas]\nlocais = "sim"', "'locais'"),
        ('raizes = ["x"]\n[rotinas]\nfiltro = "a"', "'filtro'"),
        ('raizes = ["x"]\n[rotinas]\nssh = ["a"]', "'ssh'"),
        ('raizes = ["x"]\n[[rotinas.ssh]]\nnome = "a"', "'destino'"),
        ('raizes = ["x"]\n[[rotinas.ssh]]\ndestino = "h"', "'nome'"),
        ('raizes = ["x"]\n[[rotinas.ssh]]\nnome = "a"\ndestino = "-oProxyCommand=x"', "não pode começar com"),
        (
            'raizes = ["x"]\n[[rotinas.ssh]]\nnome = "a"\ndestino = "h"\n[[rotinas.ssh]]\nnome = "a"\ndestino = "i"',
            "repetido",
        ),
        ('raizes = ["x"]\nfontes = ["worktrees"]', "'projetos' é obrigatória"),
        ('raizes = ["x"]\nprogresso_ordem = ["LEIAME.md"]', "progresso_ordem"),
        ('raizes = ["x"]\nprojetos = 1', "'projetos'"),
        ('raizes = ["x"]\n[projetos.a]\ndescricao = 3', "'descricao'"),
    ],
)
def test_erros(tmp_path, texto, trecho):
    with pytest.raises(ErroConfig, match=trecho):
        config.carregar(toml(tmp_path, texto))


def test_arquivo_inexistente(tmp_path):
    with pytest.raises(ErroConfig, match="não encontrado"):
        config.carregar(tmp_path / "nao-existe.toml")


def test_exemplo_carrega():
    from importlib import resources

    texto = resources.files("lampiao").joinpath("config.exemplo.toml").read_text(encoding="utf-8")
    import tempfile
    from pathlib import Path

    with tempfile.TemporaryDirectory() as d:
        arq = Path(d) / "c.toml"
        arq.write_text(texto, encoding="utf-8")
        assert config.carregar(arq)["fontes"] == ["projetos", "progresso", "worktrees"]
