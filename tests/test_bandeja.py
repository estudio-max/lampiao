import builtins
from datetime import datetime

import pytest

from lampiao import bandeja
from lampiao.__main__ import atualizar, main

AGORA = datetime(2026, 12, 10, 22, 10)


def st(*gravidades):
    return {"acoes": [{"gravidade": g, "titulo": f"acao {i}", "chave": f"k{i}"} for i, g in enumerate(gravidades)]}


def test_resumo_ok():
    r = bandeja.resumo(st(), agora=AGORA)
    assert r == {"nivel": "ok", "total": 0, "titulo": "Lampião: nada precisa de você · 22:10"}


def test_resumo_so_info_e_aviso():
    assert bandeja.resumo(st("info", "info"), agora=AGORA)["nivel"] == "info"
    r = bandeja.resumo(st("info", "aviso"), agora=AGORA)
    assert (r["nivel"], r["total"]) == ("aviso", 2)
    assert r["titulo"] == "Lampião: 2 alertas · 22:10"


def test_resumo_critico_singular_e_plural():
    r = bandeja.resumo(st("critica"), agora=AGORA)
    assert r["nivel"] == "critica"
    assert r["titulo"] == "Lampião: 1 alerta (1 crítico) · 22:10"
    r = bandeja.resumo(st("aviso", "critica", "critica", "info"), agora=AGORA)
    assert r["titulo"] == "Lampião: 4 alertas (2 críticos) · 22:10"


def test_resumo_erro_e_status_none():
    r = bandeja.resumo(None, "falhou a coleta")
    assert (r["nivel"], r["total"]) == ("erro", 0)
    assert r["titulo"] == "Lampião: erro — falhou a coleta"
    assert bandeja.resumo(st("critica"), "x")["nivel"] == "erro"
    assert bandeja.resumo(None)["nivel"] == "erro"


def test_resumo_titulo_limitado_a_127():
    r = bandeja.resumo(None, "ab cd " * 500)
    assert len(r["titulo"]) <= 127
    assert "\n" not in bandeja.resumo(None, "a\nb")["titulo"]


def test_novas_criticas():
    s = st("critica", "critica", "aviso")
    assert bandeja.novas_criticas(None, s) == []
    assert [a["chave"] for a in bandeja.novas_criticas({"k0"}, s)] == ["k1"]
    assert bandeja.novas_criticas({"k0", "k1"}, s) == []
    assert bandeja.novas_criticas(set(), st("aviso")) == []
    assert bandeja.chaves_criticas(s) == {"k0", "k1"}


def test_desenhar():
    pytest.importorskip("PIL")
    img = bandeja.desenhar("aviso", 0, tamanho=32)
    assert img.size == (32, 32) and img.mode == "RGBA"
    assert img.getpixel((16, 16)) == (*bandeja.CORES["aviso"], 255)
    assert img.getpixel((0, 0))[3] == 0  # fora do círculo é transparente
    for nivel in bandeja.CORES:
        assert bandeja.desenhar(nivel, 0).getpixel((32, 32)) == (*bandeja.CORES[nivel], 255)
    com_numero = bandeja.desenhar("critica", 3)
    assert com_numero.tobytes() != bandeja.desenhar("critica", 0).tobytes()
    assert bandeja.desenhar("critica", 10).size == (64, 64)
    assert bandeja.desenhar("ok", 250).size == (64, 64)


def _config(tmp_path, raiz):
    cfg = tmp_path / "config.toml"
    cfg.write_text(f'raizes = ["{raiz.as_posix()}"]\n', encoding="utf-8")
    return cfg


def test_main_sem_pystray(monkeypatch, tmp_path, raiz, capsys):
    real = builtins.__import__

    def falso(nome, *a, **k):
        if nome.split(".")[0] in ("pystray", "PIL"):
            raise ImportError(nome)
        return real(nome, *a, **k)

    monkeypatch.setattr(builtins, "__import__", falso)
    assert main(["bandeja", "--config", str(_config(tmp_path, raiz))]) == 5
    assert bandeja.main(["--config", str(_config(tmp_path, raiz))]) == 5
    assert "lampiao[desktop]" in capsys.readouterr().err


def test_main_config_invalido_e_minutos(tmp_path, capsys):
    assert bandeja.main(["--config", str(tmp_path / "nao-existe.toml")]) == 2
    assert "não encontrado" in capsys.readouterr().err
    for m in ("4", "1441"):
        assert bandeja.main(["--config", str(tmp_path / "x.toml"), "--minutos", m]) == 2
        assert "--minutos" in capsys.readouterr().err


def test_cli_bandeja_delega(tmp_path):
    assert main(["bandeja", "--config", str(tmp_path / "x.toml"), "--minutos", "1"]) == 2


def test_atualizar_exposto(tmp_path, raiz, capsys):
    rc, status, erro = atualizar(str(tmp_path / "nao-existe.toml"), imprimir=False)
    assert (rc, status) == (2, None) and "não encontrado" in erro
    cfg = _config(tmp_path, raiz)
    rc, status, erro = atualizar(str(cfg), tmp_path / "saida", imprimir=False)
    assert (rc, erro) == (0, None) and status["acoes"]
    assert (tmp_path / "saida" / "painel.html").is_file()
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""


def test_atualizar_cli_continua_imprimindo(tmp_path, raiz, capsys):
    cfg = _config(tmp_path, raiz)
    assert main(["atualizar", "--config", str(cfg), "--pasta", str(tmp_path / "s")]) == 0
    assert "painel gerado" in capsys.readouterr().out
