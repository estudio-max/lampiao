import pytest

from lampiao import agendar
from lampiao.__main__ import main

PY, CFG, PASTA = "/usr/bin/python3", "/h/cfg.toml", "/h/saida"


def _cron(minutos):
    return agendar.texto("linux", PY, CFG, PASTA, minutos).splitlines()


def test_windows_usa_schtasks_com_aspas_escapadas():
    t = agendar.texto("win32", r"C:\Py\python.exe", r"C:\c\config.toml", r"C:\c", 30)
    primeira = t.splitlines()[0]
    assert primeira.startswith('schtasks /Create /SC MINUTE /MO 30 /TN "Lampião" /TR "')
    assert r"\"C:\Py\python.exe\" -m lampiao atualizar --config \"C:\c\config.toml\" --pasta \"C:\c\"" in primeira
    assert 'schtasks /Delete /TN "Lampião"' in t and "1439" in t and "PowerShell" in t
    assert "variáveis de ambiente" in t


def test_windows_um_dia_usa_daily():
    assert agendar.texto("win32", "p", "c", "d", 1440).splitlines()[0].startswith("schtasks /Create /SC DAILY /TN")


@pytest.mark.parametrize(
    "minutos,expr",
    [(5, "*/5 * * * *"), (30, "*/30 * * * *"), (60, "0 */1 * * *"), (120, "0 */2 * * *"), (1440, "0 0 * * *")],
)
def test_cron_valores_exatos(minutos, expr):
    linhas = _cron(minutos)
    assert linhas[0] == f'{expr} "{PY}" -m lampiao atualizar --config "{CFG}" --pasta "{PASTA}" >/dev/null 2>&1'
    assert not any(x.startswith("#") for x in linhas)
    assert any("crontab -e" in x for x in linhas) and "variáveis de ambiente" in linhas[-1]


@pytest.mark.parametrize(
    "minutos,arredondado", [(7, 6), (8, 6), (45, 30), (50, 60), (100, 120), (90, 60), (1430, 1440)]
)
def test_cron_arredonda_e_avisa(minutos, arredondado):
    linhas = _cron(minutos)
    assert linhas[0] == f"# {minutos} min não cabe no cron; arredondado para {arredondado} min"
    assert linhas[1].startswith(("*/", "0 "))
    assert linhas[1].endswith(">/dev/null 2>&1")


@pytest.mark.parametrize("minutos", ["4", "1441", "0", "-5"])
def test_cli_valida_minutos(minutos, capsys, tmp_path):
    assert main(["agendar", "--config", str(tmp_path / "c.toml"), "--minutos", minutos]) == 2
    assert "entre 5 e 1440" in capsys.readouterr().err


def test_cli_imprime_caminhos_absolutos_e_nao_cria_nada(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert main(["agendar", "--config", "c.toml", "--pasta", "saida", "--minutos", "15"]) == 0
    saida = capsys.readouterr().out
    assert str(tmp_path / "c.toml") in saida and str(tmp_path / "saida") in saida
    assert "atualizar" in saida
    assert sorted(p.name for p in tmp_path.iterdir()) == []  # nada criado
