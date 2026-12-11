import base64
import hashlib
import json
import re
from pathlib import Path

from lampiao import painel
from tests.test_painel import _acao, _proj, _vazio

JS = Path(painel.__file__).with_name("painel.js")
EXECUTAVEL = re.compile(r"<script>(.*?)</script>", re.S)
JSON_TEXTOS = re.compile(r'<script type="application/json" id="lampiao-textos">.*?</script>', re.S)
META_CSP = re.compile(r'<meta http-equiv="Content-Security-Policy"[^>]*>')
ESTILO = re.compile(r"<style>.*?</style>", re.S)


def _status():
    st = _vazio()
    st["projetos"] = [_proj("a", descricao="</script><b>x</b>"), _proj("b")]
    st["acoes"] = [_acao("critica", "a", "k1")]
    return st


def _sem_camada(h):
    h = META_CSP.sub("", JSON_TEXTOS.sub("", EXECUTAVEL.sub("", h)))
    return ESTILO.sub("<style></style>", h.replace(' class="sem-js"', ""))


def test_um_unico_script_executavel_no_fim_do_body_com_hash_certo():
    h = painel.gerar(_status())
    scripts = EXECUTAVEL.findall(h)
    assert len(scripts) == 1 and h.count("<script") == 2
    assert h.rstrip().endswith("</script></body></html>") and h.index("</footer>") < h.index("<script")
    esperado = base64.b64encode(hashlib.sha256(scripts[0].encode("utf-8")).digest()).decode()
    csp = META_CSP.search(h).group(0)
    assert f"script-src 'sha256-{esperado}'" in csp and "default-src 'none'" in csp and "connect-src" not in csp
    assert "img-src data:" in csp and h.index(csp) < h.index("<style>")
    assert scripts[0] == JS.read_text(encoding="utf-8").replace("\r\n", "\n")
    assert '<html lang="pt-BR" class="sem-js">' in h


def test_sem_js_e_a_pagina_da_fase_9():
    st = _status()
    puro = painel.gerar(st, js=False)
    assert "<script" not in puro and "Content-Security-Policy" not in puro and "sem-js" not in puro
    assert _sem_camada(painel.gerar(st)) == _sem_camada(puro)  # byte a byte, fora da camada e do CSS dela


def test_json_de_textos_escapado(monkeypatch):
    monkeypatch.setitem(painel.t.JS, "fechar", "</script><script>alert(1)</script> & <!--")
    h = painel.gerar(_status())
    assert h.count("<script") == 2 and h.count("</script>") == 2
    bloco = JSON_TEXTOS.search(h).group(0)
    dados = bloco.split(">", 1)[1].rsplit("</script", 1)[0]
    assert "<" not in dados and json.loads(dados)["fechar"] == "</script><script>alert(1)</script> & <!--"


def test_descricao_maliciosa_continua_escapada():
    h = painel.gerar(_status())
    assert "&lt;/script&gt;&lt;b&gt;x&lt;/b&gt;" in h and "</script><b>" not in h


def test_painel_js_sem_apis_proibidas():
    js = JS.read_text(encoding="utf-8")
    proibidos = [
        r"\binnerHTML\b", r"\bouterHTML\b", r"\binsertAdjacentHTML\b", r"\bdocument\.write", r"\beval\s*\(",
        r"\bnew\s+Function\b", r"\bsetTimeout\s*\(\s*[\"'`]", r"\bsetInterval\s*\(\s*[\"'`]", r"\bfetch\s*\(",
        r"\bXMLHttpRequest\b", r"\bWebSocket\b", r"\bsendBeacon\b", r"\bimport\s*\(", r"</script", r"<!--",
    ]  # fmt: skip
    for p in proibidos:
        assert not re.search(p, js), p
    assert js.startswith("/*") and '"use strict"' in js
    assert js.index('classList.remove("sem-js")') < js.index("function normalizar")  # troca de classe primeiro
    for m in re.finditer(r"(?:localStorage|sessionStorage)\.\w+\(\s*(\S+)", js):
        assert m.group(1).startswith('"lampiao:"'), m.group(0)


def test_css_dependente_de_js_fica_atras_de_html_js():
    css = re.sub(r"/\*.*?\*/", "", painel.CSS_JS, flags=re.S)
    css = re.sub(r"@keyframes[^{]+\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}", "", css)
    seletores = re.findall(r"(?:^|[}{])\s*([^@{}\n][^{}]*)\{", css)
    assert seletores
    for s in seletores:
        for parte in s.split(","):
            assert parte.strip().startswith("html.js"), parte
    assert "html.js" not in painel.CSS and "prefers-reduced-motion" in painel.CSS_JS
    assert "html.js" not in painel.gerar(_status(), js=False)
