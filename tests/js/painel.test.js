// Lógica pura do painel.js, carregada com `vm` (sem navegador, sem jsdom, sem npm): node --test tests/js/
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const ctx = vm.createContext({ module: {}, console });
vm.runInContext(fs.readFileSync(path.join(__dirname, "..", "..", "lampiao", "painel.js"), "utf8"), ctx);
const L = ctx.__lampiaoTeste;
const plano = (x) => JSON.parse(JSON.stringify(x)); // arrays do vm têm outro protótipo
const T = {
  idade_agora: "há menos de 1 min", idade_min: "há {n} min", idade_horas: "há {n} h",
  idade_dia: "há 1 dia", idade_dias: "há {n} dias",
  marca_escondida_uma: "(1 escondida)", marca_escondidas_n: "({n} escondidas)",
};

test("só expõe a lógica fora do navegador, sem tocar no DOM", () => {
  assert.equal(typeof L.normalizar, "function");
});

test("normalizar tira acento e caixa", () => {
  assert.equal(L.normalizar("Ação ÚNICA — Pão"), "acao unica — pao");
});

test("aplicarOrdem: salva primeiro, descarta ids que sumiram e repetidos, novos no fim", () => {
  assert.deepEqual(plano(L.aplicarOrdem(["a", "b", "c", "d"], ["c", "x", "a", "c"])), ["c", "a", "b", "d"]);
  assert.deepEqual(plano(L.aplicarOrdem(["a", "b"], null)), ["a", "b"]);
  assert.deepEqual(plano(L.aplicarOrdem([], ["a"])), []);
});

test("moverOrdem: anda uma posição, pula escondidos, para nas pontas", () => {
  let r = L.moverOrdem(["a", "b", "c"], "b", 1);
  assert.deepEqual(r.ids, ["a", "c", "b"]);
  assert.deepEqual([r.posicao, r.total, r.moveu], [3, 3, true]);
  r = L.moverOrdem(["a", "h", "b"], "a", 1, new Set(["h"]));
  assert.deepEqual(r.ids, ["h", "b", "a"]);
  assert.deepEqual([r.posicao, r.total], [2, 2]);
  r = L.moverOrdem(["a", "b"], "a", -1);
  assert.equal(r.moveu, false);
  assert.deepEqual(r.ids, ["a", "b"]);
});

test("idadeTexto e dadosAntigos", () => {
  const g = "2026-12-11T09:30:00-03:00";
  const t0 = Date.parse(g);
  const min = 60000;
  assert.equal(L.idadeTexto(g, t0 + 20000, T), "há menos de 1 min");
  assert.equal(L.idadeTexto(g, t0 + 3 * min, T), "há 3 min");
  assert.equal(L.idadeTexto(g, t0 + 125 * min, T), "há 2 h");
  assert.equal(L.idadeTexto(g, t0 + 25 * 60 * min, T), "há 25 h");
  assert.equal(L.idadeTexto(g, t0 + 72 * 60 * min, T), "há 3 dias");
  assert.equal(L.idadeTexto("lixo", t0, T), "");
  assert.equal(L.idadeTexto(g, t0 - 5 * min, T), "há menos de 1 min");
  assert.equal(L.dadosAntigos(g, t0 + 120 * min), false);
  assert.equal(L.dadosAntigos(g, t0 + 121 * min), true);
  assert.equal(L.dadosAntigos("lixo", t0), false);
});

test("filtrarBusca: substring sem acento, vazio devolve tudo", () => {
  const itens = [
    { rotulo: "loja-online", extra: "Cerâmica artesanal" },
    { rotulo: "Ações", extra: "" },
    { rotulo: "estudos-ml", extra: "" },
  ];
  assert.equal(L.filtrarBusca(itens, "").length, 3);
  assert.deepEqual(L.filtrarBusca(itens, "acoes").map((i) => i.rotulo), ["Ações"]);
  assert.deepEqual(L.filtrarBusca(itens, " CERAMICA ").map((i) => i.rotulo), ["loja-online"]);
  assert.deepEqual(L.filtrarBusca(itens, "zzz"), []);
});

test("deveRecarregar só com a aba visível, sem janelas, caixas, foco e sem pausa", () => {
  const livre = { visivel: true, pausado: false, janelasAbertas: false, caixaAberta: false, focoEmJanela: false };
  assert.equal(L.deveRecarregar(livre), true);
  for (const k of ["pausado", "janelasAbertas", "caixaAberta", "focoEmJanela"]) {
    assert.equal(L.deveRecarregar({ ...livre, [k]: true }), false, k);
  }
  assert.equal(L.deveRecarregar({ ...livre, visivel: false }), false);
});

test("extrairChave lê a chave do comando mostrado no cartão", () => {
  assert.equal(L.extrairChave("lampiao ocultar git-sujo:loja", "lampiao ocultar {chave}"), "git-sujo:loja");
  assert.equal(L.extrairChave("outra coisa", "lampiao ocultar {chave}"), "");
});

test("rotuloContador marca as escondidas", () => {
  assert.equal(L.rotuloContador("CRÍTICO", 2, 0, T), "CRÍTICO 2");
  assert.equal(L.rotuloContador("CRÍTICO", 0, 1, T), "CRÍTICO 0 (1 escondida)");
  assert.equal(L.rotuloContador("CRÍTICO", 1, 3, T), "CRÍTICO 1 (3 escondidas)");
});

test("limitar e formatar", () => {
  assert.equal(L.limitar(-5, 0, 10), 0);
  assert.equal(L.limitar(50, 0, 10), 10);
  assert.equal(L.limitar(5, 0, -3), 0);
  assert.equal(L.formatar("{a} e {b} {c}", { a: 1, b: "x" }), "1 e x {c}");
});
