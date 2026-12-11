"""`lampiao contexto`: lê o status já gravado, em Markdown curto; nunca falha (código 0)."""

import json
import os
from datetime import datetime, timedelta

import pytest

from lampiao import contexto
from lampiao.__main__ import main


def acao(grav, titulo, projeto_id, como="Faça isso."):
    return {
        "gravidade": grav,
        "titulo": titulo,
        "detalhe": "d",
        "projeto_id": projeto_id,
        "origem": "git",
        "como_resolver": como,
        "chave": f"k:{titulo}",
    }


def status_de(tmp_path, horas=0, **extra):
    pa, pb = tmp_path / "app", tmp_path / "app" / "sub"
    pb.mkdir(parents=True)
    quando = datetime.now().astimezone() - timedelta(hours=horas)
    st = {
        "versao": 2,
        "gerado_em": quando.isoformat(timespec="seconds"),
        "lampiao": "0",
        "duracao_s": 0,
        "fontes": {},
        "projetos": [
            {
                "id": "app",
                "nome": "App",
                "pasta": str(pa),
                "git": {"branch": "main", "ultimo_commit": None, "sujo": 3, "a_frente": 2},
                "progresso": {"concluido": 12, "pendente": 8, "bloqueado": 0, "fonte": "STEPS.md"},
            },
            {"id": "sub", "nome": "Sub", "pasta": str(pb), "git": None, "progresso": None},
            {
                "id": "limpo",
                "nome": "Limpo",
                "pasta": str(tmp_path / "limpo"),
                "git": {"branch": "dev", "ultimo_commit": None, "sujo": 0, "a_frente": 0},
                "progresso": None,
            },
        ],
        "worktrees": {},
        "acoes": [
            acao("critica", "Rotina falhou", None),
            acao("aviso", "Git sujo", "app", "Faça commit."),
            acao("info", "Mesclada", "app"),
            acao("aviso", "Outro", "sub"),
        ],
    }
    st.update(extra)
    arq = tmp_path / "status.json"
    arq.write_text(json.dumps(st), encoding="utf-8")
    return arq


def rodar(capsys, *args):
    rc = main(["contexto", *args])
    c = capsys.readouterr()
    return rc, c.out, c.err


def test_projeto_por_nome_ou_id(tmp_path, capsys):
    arq = status_de(tmp_path)
    for ref in ("app", "APP"):
        rc, out, err = rodar(capsys, ref, "--status", str(arq))
        assert rc == 0 and err == ""
        assert "## Lampião — App" in out
        assert "12 de 20 concluídos (60%), fonte: STEPS.md" in out
        assert "branch main, 3 arquivos não commitados, 2 commits à frente" in out
        assert "- [Aviso] Git sujo — Faça commit." in out
        assert "Outro" not in out and "Rotina falhou" not in out  # ações de outros projetos ficam de fora
        assert out.rstrip().splitlines()[-1].startswith("_Status de ")
        assert "antigo" not in out


def test_projeto_sem_acoes_sem_git_e_sem_progresso(tmp_path, capsys):
    arq = status_de(tmp_path)
    _, out, _ = rodar(capsys, "limpo", "--status", str(arq))
    assert "branch dev, limpo" in out and "sem arquivo de progresso" in out
    assert "Nada precisa de você neste projeto." in out
    _, out, _ = rodar(capsys, "sub", "--status", str(arq))
    assert "sem git" in out


def test_projeto_pela_pasta_atual_vence_a_mais_longa(tmp_path, capsys, monkeypatch):
    arq = status_de(tmp_path)
    monkeypatch.chdir(tmp_path / "app")
    assert "## Lampião — App" in rodar(capsys, "--status", str(arq))[1]
    monkeypatch.chdir(tmp_path / "app" / "sub")
    assert "## Lampião — Sub" in rodar(capsys, "--status", str(arq))[1]


def test_pasta_vizinha_de_mesmo_prefixo_nao_conta(tmp_path, capsys, monkeypatch):
    arq = status_de(tmp_path)
    (tmp_path / "app-2").mkdir()
    monkeypatch.chdir(tmp_path / "app-2")
    assert "visão geral" in rodar(capsys, "--status", str(arq))[1]


def test_sem_correspondencia_vira_visao_geral(tmp_path, capsys, monkeypatch):
    arq = status_de(tmp_path)
    monkeypatch.chdir(tmp_path)
    rc, out, _ = rodar(capsys, "--status", str(arq))
    assert rc == 0 and "## Lampião — visão geral" in out
    assert "4 ações: 1 críticas, 2 avisos, 1 informações." in out
    assert out.index("Rotina falhou") < out.index("Git sujo") < out.index("Mesclada")


def test_max_limita_as_acoes(tmp_path, capsys):
    arq = status_de(tmp_path)
    _, out, _ = rodar(capsys, "--status", str(arq), "--max", "2")
    assert out.count("\n- [") == 2 and "… e mais 2." in out


def test_status_antigo(tmp_path, capsys):
    arq = status_de(tmp_path, horas=30)
    _, out, _ = rodar(capsys, "app", "--status", str(arq))
    assert out.rstrip().endswith("(antigo: rode lampiao atualizar)_")


def test_status_ausente_ou_invalido_codigo_0_e_stderr(tmp_path, capsys):
    rc, out, err = rodar(capsys, "--status", str(tmp_path / "nao-existe.json"))
    assert rc == 0 and out == "" and "rode lampiao atualizar" in err
    ruim = tmp_path / "ruim.json"
    for conteudo in ("{quebrado", '{"versao": 1}', "[]"):
        ruim.write_text(conteudo, encoding="utf-8")
        rc, out, err = rodar(capsys, "--status", str(ruim))
        assert rc == 0 and out == "" and "rode lampiao atualizar" in err


def test_projeto_inexistente_codigo_0_e_stderr(tmp_path, capsys):
    arq = status_de(tmp_path)
    rc, out, err = rodar(capsys, "fantasma", "--status", str(arq))
    assert rc == 0 and out == "" and "fantasma" in err


def test_status_padrao_na_pasta_do_config(tmp_path, capsys):
    status_de(tmp_path)
    cfg = tmp_path / "config.toml"
    cfg.write_text('raizes = ["x"]\n', encoding="utf-8")
    rc, out, err = rodar(capsys, "app", "--config", str(cfg))
    assert rc == 0 and err == "" and "## Lampião — App" in out


def test_limite_de_tamanho_preserva_o_rodape(tmp_path, capsys):
    longa = "x" * 300
    muitas = [acao("aviso", f"Ação {i}", "app", longa) for i in range(30)]
    arq = status_de(tmp_path, acoes=muitas)
    for args in ([], ["app"]):
        _, out, _ = rodar(capsys, *args, "--status", str(arq), "--max", "30")
        assert len(out.rstrip("\n")) <= contexto.LIMITE
        assert "…" in out and out.rstrip().splitlines()[-1].startswith("_Status de ")


@pytest.mark.skipif(os.name != "nt", reason="caixa da pasta só difere no Windows")
def test_pasta_atual_ignora_caixa_no_windows(tmp_path, capsys, monkeypatch):
    arq = status_de(tmp_path)
    monkeypatch.chdir(str(tmp_path / "app").swapcase())
    assert "## Lampião — App" in rodar(capsys, "--status", str(arq))[1]


@pytest.mark.parametrize("n,txt", [(1, "1 bloqueado"), (2, "2 bloqueados")])
def test_bloqueados_singular_e_plural(n, txt):
    p = {"concluido": 1, "pendente": 1, "bloqueado": n, "fonte": "STEPS.md"}
    assert contexto._progresso(p).endswith(", " + txt)
