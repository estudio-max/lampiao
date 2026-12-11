"""Extração e limpeza da descrição dos projetos (portado, com nomes fictícios)."""

import pytest

from lampiao import sanear
from lampiao.fontes import projetos

README = """# Meu Projeto

[![build](https://ci.example.com/badge.svg)](https://ci.example.com)
![logo](logo.png)

[Docs](https://x.example.com) | [Blog](https://y.example.com)

| col | col |
|---|---|
| a | b |

```
texto dentro de codigo nao conta
```

- item de lista nao conta

Este projeto **gerencia** convênios de estágio da [Escola](https://escola.example.com). Veja https://exemplo.com/x para detalhes. Segunda frase curta aqui. Terceira não entra.

Outro parágrafo que não entra.
"""


def test_readme_com_badges_titulos_tabela_e_codigo(tmp_path):
    (tmp_path / "README.md").write_text(README, encoding="utf-8")
    d = projetos.extrair_descricao(tmp_path)
    assert d.startswith("Este projeto gerencia convênios de estágio da Escola.")
    assert "http" not in d and "**" not in d and "[" not in d and "Terceira" not in d and "codigo" not in d


def test_ordem_readme_requirements_claude_package_pyproject(tmp_path):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "x"\ndescription = "Biblioteca de cálculo de notas."\n', encoding="utf-8"
    )
    assert projetos.extrair_descricao(tmp_path) == "Biblioteca de cálculo de notas."
    (tmp_path / "package.json").write_text('{"name": "x", "description": "App de gestão de turmas."}', encoding="utf-8")
    assert projetos.extrair_descricao(tmp_path) == "App de gestão de turmas."
    (tmp_path / "CLAUDE.md").write_text("# C\n\nRegras do agente para este repositório de testes.\n", encoding="utf-8")
    assert projetos.extrair_descricao(tmp_path).startswith("Regras do agente")
    (tmp_path / "REQUIREMENTS.md").write_text(
        "# R\n\nPainel diário de status de todos os projetos.\n", encoding="utf-8"
    )
    assert projetos.extrair_descricao(tmp_path).startswith("Painel diário")
    (tmp_path / "README.md").write_text("# T\n\nO README vence os demais arquivos de descrição.\n", encoding="utf-8")
    assert projetos.extrair_descricao(tmp_path).startswith("O README vence")


def test_sem_arquivo_e_arquivo_so_com_ruido(tmp_path):
    assert projetos.extrair_descricao(tmp_path) is None
    (tmp_path / "README.md").write_text("# T\n\n![x](a.png)\n\n| a | b |\n|--|--|\n", encoding="utf-8")
    assert projetos.extrair_descricao(tmp_path) is None


def test_limite_220_por_palavra_com_reticencias_e_so_4kb(tmp_path):
    (tmp_path / "README.md").write_text("# T\n\n" + "palavra " * 80 + "\n", encoding="utf-8")
    d = projetos.extrair_descricao(tmp_path)
    assert len(d) <= 220 and d.endswith("…") and not d.endswith(" …")
    (tmp_path / "README.md").write_text("# T\n\n" + ("x" * 5000) + "\n\nTexto depois dos 4 KB.\n", encoding="utf-8")
    assert projetos.extrair_descricao(tmp_path) is None


def test_url_token_e_chave_removidos(tmp_path):
    (tmp_path / "README.md").write_text(
        "# T\n\nServe dados em https://api.exemplo.com/v1?token=abc123 com a chave ABCDEFGHIJKLMNOPQRSTUVWXYZ0123 no cabeçalho.\n",
        encoding="utf-8",
    )
    d = projetos.extrair_descricao(tmp_path)
    assert d and "http" not in d and "token" not in d.lower() and "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123" not in d
    assert "[oculto]" not in d


def test_limpar_descricao_curta_ou_sem_espaco_vira_none():
    assert projetos.limpar_descricao("curta") is None
    assert projetos.limpar_descricao("") is None
    assert projetos.limpar_descricao("palavra_unica_bem_longa") is None


def test_verificar_status_descricao_longa_ok_mas_url_e_token_nao():
    sanear.verificar_status({"projetos": [{"pasta": "x", "descricao": "a" * 40 + " texto"}]})
    with pytest.raises(ValueError):
        sanear.verificar_status({"projetos": [{"pasta": "x", "descricao": "veja https://exemplo.com"}]})
    with pytest.raises(ValueError):
        sanear.verificar_status({"projetos": [{"pasta": "x", "descricao": "token=abc"}]})
    with pytest.raises(ValueError):  # outros campos seguem sem isenção de sequência longa
        sanear.verificar_status({"projetos": [{"pasta": "x", "tipo": "a" * 40}]})
