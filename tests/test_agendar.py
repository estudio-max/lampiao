import pytest

from lampiao import agendar
from lampiao.__main__ import main

PY, CFG, PASTA = "/usr/bin/python3", "/h/cfg.toml", "/h/saida"


def _cron(minutos):
    return agendar.texto("linux", PY, CFG, PASTA, minutos).splitlines()


def test_windows_usa_powershell_nativo_com_pythonw():
    t = agendar.texto("win32", r"C:\Py\python.exe", r"C:\Users\Ana O'Neil\config.toml", r"C:\c", 30)
    linhas = t.splitlines()
    assert linhas[0] == (
        r"$acao = New-ScheduledTaskAction -Execute 'C:\Py\pythonw.exe' "
        r"""-Argument '-m lampiao atualizar --config "C:\Users\Ana O''Neil\config.toml" --pasta "C:\c"'"""
    )
    assert "-RepetitionInterval (New-TimeSpan -Minutes 30)" in linhas[1]
    assert linhas[2] == "Register-ScheduledTask -TaskName 'Lampião' -Action $acao -Trigger $quando"
    assert "Unregister-ScheduledTask -TaskName 'Lampião' -Confirm:$false" in t and "PowerShell" in t
    assert "variáveis de ambiente" in t and "schtasks" not in t


def test_windows_um_dia_e_python_sem_nome_padrao():
    t = agendar.texto("win32", r"C:\x\py.exe", "c", "d", 1440)
    assert "-Minutes 1440" in t and "-Execute 'C:\\x\\py.exe'" in t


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
