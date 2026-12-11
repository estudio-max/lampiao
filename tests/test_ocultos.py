import json

from lampiao import coleta, config, painel
from lampiao.__main__ import main
from tests.conftest import cfg_para


def _cfg_arquivo(tmp_path, raiz):
    arq = tmp_path / "cfg" / "config.toml"
    arq.parent.mkdir()
    arq.write_text(f'raizes = ["{raiz.as_posix()}"]\n', encoding="utf-8")
    return arq


def test_ocultar_listar_desfazer_e_duplicado(tmp_path, capsys):
    arq = tmp_path / "config.toml"
    oc = tmp_path / "ocultos.txt"
    assert main(["ocultar", "--config", str(arq), "git-sujo:app-a", "app-b"]) == 0
    assert main(["ocultar", "--config", str(arq), "app-b", "x"]) == 0  # app-b não duplica
    assert oc.read_text(encoding="utf-8").splitlines() == ["git-sujo:app-a", "app-b", "x"]
    capsys.readouterr()
    assert main(["ocultar", "--listar", "--config", str(arq)]) == 0
    assert capsys.readouterr().out.split() == ["app-b", "git-sujo:app-a", "x"]
    assert main(["ocultar", "--desfazer", "--config", str(arq), "app-b", "nao-existe"]) == 0
    assert config.ler_ocultos(oc) == ["git-sujo:app-a", "x"]
    assert not list(tmp_path.glob("*.tmp"))


def test_ocultar_sem_item_ou_item_invalido(tmp_path, capsys):
    arq = str(tmp_path / "config.toml")
    assert main(["ocultar", "--config", arq]) == 2
    assert main(["ocultar", "--config", arq, "dois itens"]) == 2
    assert main(["ocultar", "--config", arq, "a#b"]) == 2
    assert not (tmp_path / "ocultos.txt").exists()
    assert "lampiao:" in capsys.readouterr().err


def test_arquivo_com_comentarios_e_preservado(tmp_path):
    oc = tmp_path / "ocultos.txt"
    oc.write_text("# meus ocultos\n\napp-a  # velho\nb\n", encoding="utf-8")
    assert config.ler_ocultos(oc) == ["app-a", "b"]
    config.alterar_ocultos(oc, ["c", "b"])
    config.alterar_ocultos(oc, ["app-a"], desfazer=True)
    assert oc.read_text(encoding="utf-8") == "# meus ocultos\n\nb\nc\n"


def test_carregar_le_ocultos_ao_lado_do_config(tmp_path, raiz):
    arq = _cfg_arquivo(tmp_path, raiz)
    assert config.carregar(arq)["ocultos"] == []
    (arq.parent / "ocultos.txt").write_text("zeta\nalfa\n", encoding="utf-8")
    assert config.carregar(arq)["ocultos"] == ["alfa", "zeta"]
    assert config.caminho(arq) == arq


def test_montar_oculta_por_chave_e_por_projeto(raiz):
    base = coleta.montar(cfg_para(raiz))
    sujo = next(a for a in base["acoes"] if a["chave"] == "git-sujo:app-a")
    assert "ocultos" not in base and not any(p.get("oculto") for p in base["projetos"])

    por_chave = coleta.montar(cfg_para(raiz, ocultos=[sujo["chave"]]))
    assert sujo["chave"] not in {a["chave"] for a in por_chave["acoes"]}
    assert por_chave["acoes_ocultas"] == 1 and por_chave["ocultos"] == [sujo["chave"]]
    assert len(por_chave["acoes"]) == len(base["acoes"]) - 1

    por_projeto = coleta.montar(cfg_para(raiz, ocultos=["app-a"]))
    n = sum(a["projeto_id"] == "app-a" for a in base["acoes"])
    assert n >= 1 and por_projeto["acoes_ocultas"] == n
    assert not any(a["projeto_id"] == "app-a" for a in por_projeto["acoes"])
    assert [p["id"] for p in por_projeto["projetos"]] == [p["id"] for p in base["projetos"]]  # ainda em projetos
    assert [p["id"] for p in por_projeto["projetos"] if p.get("oculto")] == ["app-a"]


def test_derivar_continua_sem_filtro(raiz):
    from lampiao import acoes

    st = coleta.montar(cfg_para(raiz, ocultos=["app-a"]))
    assert any(a["projeto_id"] == "app-a" for a in acoes.derivar(st))


def test_painel_com_ocultos(raiz):
    st = coleta.montar(cfg_para(raiz, ocultos=["app-a"]))
    h = painel.gerar(st)
    assert 'id="projeto-app-a"' not in h and 'id="projeto-site-b"' in h
    assert f"{st['acoes_ocultas']} alertas ocultos." in h
    assert ">Ocultos</h2>" in h and 'href="#ocultos"' in h
    assert "<code>app-a</code>" in h and "lampiao ocultar --desfazer &lt;item&gt;" in h
    assert h.index('id="ocultos"') < h.index('id="fontes"')
    assert h.count("<script") == 2  # só o JSON de textos e o script da camada opcional
    json.dumps(st)


def test_painel_sem_ocultos_e_dica_por_acao(raiz):
    st = coleta.montar(cfg_para(raiz))
    h = painel.gerar(st)
    assert 'id="ocultos"' not in h and "alertas ocultos" not in h and 'href="#ocultos"' not in h
    for a in st["acoes"]:
        assert f"Para ocultar: <code>lampiao ocultar {a['chave']}</code>" in h
