import json
import subprocess

import pytest

from lampiao import acoes, coleta, painel
from lampiao.fontes import rotinas
from tests.conftest import cfg_para


def _win(**kw):
    d = {
        "nome": "Backup",
        "pasta": "\\",
        "estado": "Ready",
        "ultima": "2026-12-09T03:00:00.0000000-03:00",
        "resultado": 0,
        "proxima": "2026-12-10T03:00:00.0000000-03:00",
        "acao": "C:\\bk.exe /s",
    }
    d.update(kw)
    return d


# ---------- interpretar_windows ----------
def test_windows_lista_e_objeto_unico():
    a, b = _win(nome="A"), _win(nome="B")
    assert [i["nome"] for i in rotinas.interpretar_windows(json.dumps([a, b]))] == ["A", "B"]
    (i,) = rotinas.interpretar_windows(json.dumps(_win()))
    assert i == {
        "nome": "Backup",
        "agenda": None,
        "comando": "C:\\bk.exe /s",
        "ultima_execucao": "2026-12-09T03:00:00.0000000-03:00",
        "proxima_execucao": "2026-12-10T03:00:00.0000000-03:00",
        "resultado": "ok",
        "falhou": False,
    }


def test_windows_vazio():
    assert rotinas.interpretar_windows("") == [] and rotinas.interpretar_windows("  \n") == []


def test_windows_nunca_rodou():
    (i,) = rotinas.interpretar_windows(
        json.dumps(_win(ultima="1999-11-30T00:00:00.0000000-03:00", resultado=267011, proxima=None))
    )
    assert i["ultima_execucao"] is None and i["proxima_execucao"] is None
    assert i["resultado"] == "nunca rodou" and i["falhou"] is False


@pytest.mark.parametrize(
    "codigo,texto",
    [(267009, "em execução"), (267010, "desativada")],
)
def test_windows_codigos_especiais(codigo, texto):
    (i,) = rotinas.interpretar_windows(json.dumps(_win(resultado=codigo)))
    assert i["resultado"] == texto and i["falhou"] is False


@pytest.mark.parametrize("codigo,hexa", [(1, "0x1"), (-2147024894, "0x80070002"), (2147942402, "0x80070002")])
def test_windows_falha_em_hexa(codigo, hexa):
    (i,) = rotinas.interpretar_windows(json.dumps(_win(resultado=codigo)))
    assert i["resultado"] == f"falhou ({hexa})" and i["falhou"] is True


def test_windows_desativada_por_estado_nao_falha():
    (i,) = rotinas.interpretar_windows(json.dumps(_win(estado="Disabled", resultado=1)))
    assert i["resultado"] == "desativada" and i["falhou"] is False


# ---------- interpretar_crontab ----------
CRON = """# comentário
MAILTO=eu@exemplo.invalid
PATH=/usr/bin

*/5 * * * *   /usr/bin/backup --destino /mnt/x  --rapido
@reboot /opt/sobe.sh
0 3 * * 1 echo oi
linha quebrada
"""


def test_crontab_ignora_comentarios_e_ambiente():
    itens = rotinas.interpretar_crontab(CRON)
    assert [i["agenda"] for i in itens] == ["*/5 * * * *", "@reboot", "0 3 * * 1"]
    assert itens[0]["comando"] == "/usr/bin/backup --destino /mnt/x  --rapido"
    assert itens[1]["comando"] == "/opt/sobe.sh"
    assert all(i["resultado"] == "sem registro" and i["falhou"] is False for i in itens)
    assert all(i["ultima_execucao"] is None and i["proxima_execucao"] is None for i in itens)


def test_crontab_nome_truncado_e_comando_truncado():
    itens = rotinas.interpretar_crontab("* * * * * " + "ab " * 200)
    assert len(itens[0]["nome"]) == 60 and len(itens[0]["comando"]) == 300


def test_crontab_comando_saneado():
    itens = rotinas.interpretar_crontab("0 1 * * * curl -H 'x: ghp_" + "a" * 36 + "' --max-time 3")
    assert "ghp_" not in itens[0]["comando"] and "ghp_" not in itens[0]["nome"]
    assert "[oculto]" in itens[0]["comando"]


def test_filtrar_sem_diferenciar_maiusculas():
    itens = rotinas.interpretar_crontab("* * * * * /bin/Backup\n* * * * * /bin/limpa")
    assert len(rotinas.filtrar(itens, [])) == 2
    assert [i["comando"] for i in rotinas.filtrar(itens, ["BACKUP"])] == ["/bin/Backup"]
    assert rotinas.filtrar(itens, ["nada"]) == []


# ---------- coletar ----------
def _cfg(**r):
    return {"rotinas": {"locais": True, "filtro": [], "ssh": [], **r}}


def fake(respostas):
    chamadas = []

    def run(args, timeout=30):
        chamadas.append(args)
        r = respostas(args) if callable(respostas) else respostas
        if isinstance(r, Exception):
            raise r
        return r

    run.chamadas = chamadas
    return run


def test_coletar_windows_chama_powershell():
    run = fake((0, json.dumps(_win()), ""))
    r = rotinas.coletar(_cfg(), run, "win32")
    assert run.chamadas[0][:4] == ["powershell", "-NoProfile", "-NonInteractive", "-Command"]
    assert run.chamadas[0][4] == rotinas.PS_WINDOWS and rotinas.PS_WINDOWS.startswith("[Console]::OutputEncoding")
    assert r["local"]["erro"] is None and r["local"]["itens"][0]["nome"] == "Backup"


def test_coletar_linux_chama_crontab():
    run = fake((0, "0 3 * * * /bin/x\n", ""))
    r = rotinas.coletar(_cfg(), run, "linux")
    assert run.chamadas == [["crontab", "-l"]]
    assert r["local"]["itens"][0]["agenda"] == "0 3 * * *"


def test_coletar_sem_crontab_nao_e_erro():
    r = rotinas.coletar(_cfg(), fake((1, "", "no crontab for fulano")), "linux")
    assert r == {"local": {"erro": None, "itens": []}}


def test_coletar_comando_ausente_vira_erro_da_origem():
    r = rotinas.coletar(_cfg(), fake(FileNotFoundError("x")), "linux")
    assert r["local"]["itens"] == [] and "crontab" in r["local"]["erro"]


def test_coletar_timeout_json_invalido_e_codigo_ruim():
    r = rotinas.coletar(_cfg(), fake(subprocess.TimeoutExpired("x", 30)), "linux")
    assert "tempo esgotado" in r["local"]["erro"]
    r = rotinas.coletar(_cfg(), fake((0, "{ruim", "")), "win32")
    assert r["local"]["erro"] and r["local"]["itens"] == []
    r = rotinas.coletar(_cfg(), fake((5, "", "acesso negado")), "win32")
    assert "acesso negado" in r["local"]["erro"]


def test_coletar_locais_desligado_e_filtro():
    run = fake((0, "* * * * * /bin/a\n* * * * * /bin/b\n", ""))
    assert rotinas.coletar(_cfg(locais=False), run, "linux") == {} and run.chamadas == []
    r = rotinas.coletar(_cfg(filtro=["/bin/B"]), run, "linux")
    assert [i["comando"] for i in r["local"]["itens"]] == ["/bin/b"]


def test_coletar_ssh_destino_nunca_vaza_e_origens_independentes():
    ssh = [{"nome": "srv", "destino": "ana@srv.exemplo.invalid"}, {"nome": "ok", "destino": "b@outro"}]

    def resp(args):
        if "ana@srv.exemplo.invalid" in args:
            return (
                255,
                "",
                "ssh: Could not resolve hostname srv.exemplo.invalid\nana@srv.exemplo.invalid: Permission denied",
            )
        return 0, "0 1 * * * /bin/y\n", ""

    run = fake(resp)
    r = rotinas.coletar(_cfg(locais=False, ssh=ssh), run, "linux")
    assert run.chamadas[0] == [
        "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", "--", "ana@srv.exemplo.invalid", "crontab -l"
    ]  # fmt: skip
    assert r["srv"]["itens"] == [] and "Permission denied" in r["srv"]["erro"]
    assert "srv.exemplo.invalid" not in r["srv"]["erro"] and "ana@" not in r["srv"]["erro"]
    assert r["ok"]["erro"] is None and r["ok"]["itens"][0]["comando"] == "/bin/y"
    assert len(run.chamadas) == 2  # um ssh por servidor


# ---------- coleta, contrato, ações, painel ----------
def _status_com_rotinas():
    st = {
        "versao": 2,
        "gerado_em": "2026-12-10T10:00:00-03:00",
        "lampiao": "0",
        "duracao_s": 0.1,
        "fontes": {},
        "projetos": [],
        "worktrees": {},
        "rotinas": {
            "local": {
                "erro": None,
                "itens": rotinas.interpretar_windows(
                    json.dumps([_win(nome="Boa"), _win(nome="Ruim <b>", resultado=-2147024894)])
                ),
            },
            "srv": {"erro": None, "itens": []},
            "quebrado": {"erro": "crontab -l falhou (código 255): Permission denied", "itens": []},
        },
    }
    st["acoes"] = acoes.derivar(st)
    return st


def test_coleta_so_inclui_rotinas_se_ligada(raiz, monkeypatch):
    monkeypatch.setattr(rotinas, "runner", lambda a, timeout=30: (0, "0 1 * * * /bin/z\n", ""))
    monkeypatch.setattr(rotinas.sys, "platform", "linux")
    monkeypatch.setattr(rotinas, "coletar", lambda cfg: {"local": {"erro": None, "itens": []}})
    assert "rotinas" not in coleta.montar(cfg_para(raiz))
    st = coleta.montar(cfg_para(raiz, fontes=["projetos", "rotinas"]))
    assert st["rotinas"] == {"local": {"erro": None, "itens": []}} and st["fontes"]["rotinas"] == "ok"
    st = coleta.montar(cfg_para(raiz, fontes=["rotinas"]))
    assert st["projetos"] == [] and "rotinas" in st


def test_coleta_falha_da_fonte_nao_derruba(raiz, monkeypatch):
    def boom(cfg):
        raise RuntimeError("x")

    monkeypatch.setattr(rotinas, "coletar", boom)
    st = coleta.montar(cfg_para(raiz, fontes=["projetos", "rotinas"]))
    assert st["rotinas"] == {} and st["fontes"]["rotinas"]["erro"].startswith("RuntimeError")


def test_status_com_rotinas_valida_no_schema_e_grava():
    jsonschema = pytest.importorskip("jsonschema")
    from importlib import resources

    schema = json.loads(resources.files("lampiao").joinpath("schema/status-v2.json").read_text(encoding="utf-8"))
    st = _status_com_rotinas()
    jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)
    coleta.sanear.verificar_status(st)
    st["rotinas"]["local"]["itens"][0]["falhou"] = "sim"
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)
    del st["rotinas"]
    st["rotinas"] = {"x": {"erro": None, "itens": [{"nome": "a"}]}}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(st, schema, cls=jsonschema.Draft202012Validator)


def test_acoes_de_rotinas():
    st = _status_com_rotinas()
    st["rotinas"]["srv"]["itens"] = [
        {**st["rotinas"]["local"]["itens"][1], "ultima_execucao": None},
    ]
    r = {a["chave"]: a for a in acoes.derivar(st)}
    loc = r["rotina-falhou:local:ruim-b"]
    assert loc["gravidade"] == "aviso" and loc["titulo"] == "Rotina falhou: Ruim <b>"
    assert loc["detalhe"] == "Última execução em 09/12/2026 03:00 terminou com o código 0x80070002."
    assert loc["origem"] == "rotinas" and loc["projeto_id"] is None
    assert loc["como_resolver"].startswith("Abra o Agendador de Tarefas, veja o Histórico de Ruim <b>")
    rem = r["rotina-falhou:srv:ruim-b"]
    assert rem["titulo"] == "Rotina falhou em srv: Ruim <b>" and rem["detalhe"] == "Terminou com o código 0x80070002."
    err = r["rotinas-erro:quebrado"]
    assert err["titulo"] == "Rotinas indisponíveis: quebrado" and "Permission denied" in err["detalhe"]
    assert "BatchMode" in err["como_resolver"]
    st["rotinas"]["local"]["erro"] = "x"
    assert (
        "Agendador de Tarefas (Windows)"
        in {a["chave"]: a for a in acoes.derivar(st)}["rotinas-erro:local"]["como_resolver"]
    )
    assert not [a for a in acoes.derivar({**st, "rotinas": {}}) if a["origem"] == "rotinas"]


def test_painel_secao_ordem_e_estado():
    h = painel.gerar(_status_com_rotinas())
    assert h.index('id="worktrees"') < h.index('id="rotinas"') < h.index('id="fontes"')
    assert 'href="#rotinas"' in h and "<h3>Esta máquina</h3>" in h and "<h3>srv</h3>" in h
    assert "<p>Nenhuma rotina encontrada.</p>" in h and "Permission denied" in h
    assert "<strong>falhou (0x80070002)</strong>" in h and "<td>ok</td>" in h
    assert "Ruim &lt;b&gt;" in h and "Ruim <b>" not in h and "<code>C:\\bk.exe /s</code>" in h
    assert '<th scope="row">Backup' not in h and '<th scope="row">Boa</th>' in h


def test_painel_sem_rotinas_nao_mostra_secao():
    st = _status_com_rotinas()
    del st["rotinas"]
    h = painel.gerar(st)
    assert 'id="rotinas"' not in h and 'href="#rotinas"' not in h


def test_painel_nunca_mostra_destino_ssh(monkeypatch):
    cfg = _cfg(locais=False, ssh=[{"nome": "srv", "destino": "ana@srv.exemplo.invalid"}])
    run = fake((255, "", "ana@srv.exemplo.invalid: Permission denied (srv.exemplo.invalid)"))
    st = _status_com_rotinas()
    st["rotinas"] = rotinas.coletar(cfg, run, "linux")
    st["acoes"] = acoes.derivar(st)
    h = painel.gerar(st) + json.dumps(st)
    assert "srv.exemplo.invalid" not in h and "ana@" not in h and "<h3>srv</h3>" in h
