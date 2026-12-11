/* Camada opcional do painel do Lampião. Melhoria progressiva: o HTML já traz o conteúdo inteiro e este
   script só lê o que está nele. Sem rede, sem HTML montado por texto, sem executar comandos. */
(function () {
  "use strict";

  if (typeof document !== "undefined") {
    document.documentElement.classList.remove("sem-js");
    document.documentElement.classList.add("js");
  }

  // ---------------------------------------------------------------- lógica pura (testada em tests/js)

  function normalizar(texto) {
    return String(texto).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  }

  function formatar(modelo, valores) {
    return String(modelo).replace(/\{(\w+)\}/g, (m, k) => (k in valores ? String(valores[k]) : m));
  }

  function limitar(valor, min, max) {
    return Math.min(Math.max(valor, min), Math.max(min, max));
  }

  /* Ordem salva primeiro (sem ids que sumiram nem repetidos); projetos novos entram no fim, na ordem do servidor. */
  function aplicarOrdem(idsPadrao, salva) {
    const presentes = new Set(idsPadrao);
    const vistos = new Set();
    const resultado = [];
    for (const id of Array.isArray(salva) ? salva : []) {
      if (presentes.has(id) && !vistos.has(id)) {
        vistos.add(id);
        resultado.push(id);
      }
    }
    for (const id of idsPadrao) if (!vistos.has(id)) resultado.push(id);
    return resultado;
  }

  /* Troca `id` com o vizinho (delta -1 ou +1), pulando os ids em `ignorar` (escondidos). */
  function moverOrdem(ids, id, delta, ignorar) {
    const novo = ids.slice();
    const ig = ignorar || new Set();
    const i = novo.indexOf(id);
    if (i < 0) return { ids: novo, posicao: 0, total: 0, moveu: false };
    const passo = delta < 0 ? -1 : 1;
    let j = i + passo;
    while (j >= 0 && j < novo.length && ig.has(novo[j])) j += passo;
    let moveu = false;
    if (j >= 0 && j < novo.length) {
      novo.splice(i, 1);
      novo.splice(j, 0, id);
      moveu = true;
    }
    const visiveis = novo.filter((x) => !ig.has(x));
    return { ids: novo, posicao: visiveis.indexOf(id) + 1, total: visiveis.length, moveu };
  }

  function minutosDesde(gerado, agora) {
    const t = Date.parse(gerado);
    return Number.isNaN(t) ? null : Math.max(0, Math.floor((agora - t) / 60000));
  }

  function idadeTexto(gerado, agora, T) {
    const m = minutosDesde(gerado, agora);
    if (m === null) return "";
    if (m < 1) return T.idade_agora;
    if (m < 60) return formatar(T.idade_min, { n: m });
    if (m < 48 * 60) return formatar(T.idade_horas, { n: Math.floor(m / 60) });
    const d = Math.floor(m / 1440);
    return d === 1 ? T.idade_dia : formatar(T.idade_dias, { n: d });
  }

  function dadosAntigos(gerado, agora) {
    const m = minutosDesde(gerado, agora);
    return m !== null && m > 120;
  }

  function filtrarBusca(itens, termo) {
    const q = normalizar(termo).trim();
    if (!q) return itens.slice();
    return itens.filter((i) => normalizar(i.rotulo + " " + (i.extra || "")).includes(q));
  }

  /* Recarrega só quando ninguém está usando o painel. */
  function deveRecarregar(e) {
    return Boolean(e.visivel) && !e.pausado && !e.janelasAbertas && !e.caixaAberta && !e.focoEmJanela;
  }

  /* "lampiao ocultar {chave}" + "lampiao ocultar loja:x" -> "loja:x" ("" se o texto não seguir o modelo). */
  function extrairChave(texto, modelo) {
    const [pre, pos] = String(modelo).split("{chave}");
    const t = String(texto).trim();
    if (!t.startsWith(pre) || !t.endsWith(pos || "")) return "";
    return t.slice(pre.length, t.length - (pos || "").length).trim();
  }

  function rotuloContador(rotulo, visiveis, escondidas, T) {
    const base = rotulo + " " + visiveis;
    if (!escondidas) return base;
    return base + " " + (escondidas === 1 ? T.marca_escondida_uma : formatar(T.marca_escondidas_n, { n: escondidas }));
  }

  if (typeof module !== "undefined") {
    globalThis.__lampiaoTeste = {
      normalizar, formatar, limitar, aplicarOrdem, moverOrdem, idadeTexto, dadosAntigos,
      filtrarBusca, deveRecarregar, extrairChave, rotuloContador,
    };
  }

  // ---------------------------------------------------------------- interface

  const $ = (sel, raiz) => (raiz || document).querySelector(sel);
  const $$ = (sel, raiz) => Array.from((raiz || document).querySelectorAll(sel));

  function el(tag, attrs, filhos) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs || {})) {
      if (k === "texto") n.textContent = v;
      else if (k === "classe") n.className = v;
      else n.setAttribute(k, v);
    }
    for (const f of filhos || []) n.append(f);
    return n;
  }

  function armazem(tipo) {
    return {
      ler(k) {
        try {
          const v = window[tipo].getItem("lampiao:" + k);
          return v === null ? null : JSON.parse(v);
        } catch (e) {
          return null;
        }
      },
      gravar(k, v) {
        try {
          window[tipo].setItem("lampiao:" + k, JSON.stringify(v));
        } catch (e) {
          /* file:// pode bloquear: o recurso funciona, só não persiste */
        }
      },
      apagar(k) {
        try {
          window[tipo].removeItem("lampiao:" + k);
        } catch (e) {
          /* idem */
        }
      },
    };
  }

  function iniciar() {
    const bloco = document.getElementById("lampiao-textos");
    if (!bloco) return;
    const T = JSON.parse(bloco.textContent);
    const local = armazem("localStorage");
    const sessao = armazem("sessionStorage");
    const reduzido = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const barra = $(".barra");
    const mesa = $(".mesa");
    const corpo = document.body;

    const anuncio = el("div", { classe: "so-leitor", role: "status", "aria-live": "polite" });
    corpo.append(anuncio);
    function anunciar(msg) {
      anuncio.textContent = "";
      setTimeout(() => {
        anuncio.textContent = msg;
      }, 50);
    }

    // barra de tarefas: tudo que o JS acrescenta fica num bloco só
    const tb = el("div", { classe: "tb-js" });
    const tbJanelas = el("div", { classe: "tb-janelas" });
    const selosAntigos = el("span", { classe: "selo selo-aviso dados-antigos", texto: T.dados_antigos });
    selosAntigos.hidden = true;
    const btnOcultos = el("button", { type: "button", classe: "jb tb-ocultos", "aria-expanded": "false" });
    btnOcultos.hidden = true;
    const btnBusca = el("button", { type: "button", classe: "jb tb-busca", title: T.busca_title }, [
      T.busca_botao,
      el("span", { classe: "so-leitor", texto: T.busca_atalho_leitor }),
    ]);
    const btnAuto = el("button", { type: "button", classe: "jb tb-auto" });
    tb.append(selosAntigos, tbJanelas, btnOcultos, btnBusca, btnAuto);
    if (barra) barra.append(tb);

    // ------------------------------------------------------------ janelas de projeto
    const janelas = new Map();
    let zTopo = 60;
    let busca = null;
    let popover = null;

    const nomeDe = (li) => $(".nome a", li).textContent;
    const slugDe = (li) => li.id.replace(/^projeto-/, "");

    function limparClone(no) {
      if (no.nodeType !== 1) return no;
      no.removeAttribute("id");
      $$("[id]", no).forEach((n) => n.removeAttribute("id"));
      $$(".btn-esconder", no).forEach((n) => n.remove());
      return no;
    }

    function trazer(j) {
      j.z = ++zTopo;
      j.raiz.style.zIndex = String(j.z);
    }

    function janelaDaFrente() {
      return [...janelas.values()].filter((j) => !j.min).sort((a, b) => b.z - a.z)[0] || null;
    }

    function posicionar(j, x, y) {
      const r = j.raiz;
      r.style.left = limitar(x, 0, window.innerWidth - r.offsetWidth) + "px";
      r.style.top = limitar(y, 0, window.innerHeight - r.offsetHeight) + "px";
    }

    function geometria(j) {
      if (!j.min) {
        const r = j.raiz.getBoundingClientRect();
        j.geo = { x: Math.round(r.left), y: Math.round(r.top), w: Math.round(r.width), h: Math.round(r.height) };
      }
      return j.geo;
    }

    function animacao(j, classe, depois) {
      if (reduzido()) {
        depois();
        return;
      }
      j.raiz.classList.add(classe);
      let feito = false;
      const fim = () => {
        if (feito) return;
        feito = true;
        j.raiz.classList.remove(classe);
        depois();
      };
      j.raiz.addEventListener("animationend", fim, { once: true });
      setTimeout(fim, 300);
    }

    function montarCorpo(li, slug) {
      const c = el("div", { classe: "corpo jan-corpo" });
      const dica = $(".dica", li);
      if (dica) {
        const copia = limparClone(dica.cloneNode(true));
        copia.className = "jan-dica";
        c.append(copia);
      }
      const linha = document.getElementById("detalhe-" + slug);
      if (linha) {
        const cab = $$("thead th", linha.closest("table")).map((th) => th.textContent);
        const dl = el("dl", { classe: "jan-det" });
        Array.from(linha.cells).forEach((cel, i) => {
          if (i === 0) return;
          const dd = el("dd");
          cel.childNodes.forEach((f) => dd.append(limparClone(f.cloneNode(true))));
          dl.append(el("dt", { texto: cab[i] || "" }), dd);
        });
        c.append(dl);
      }
      const cartoes = $$("#acoes article.acao").filter((a) => !a.hidden && $('a[href="#projeto-' + slug + '"]', a));
      if (cartoes.length) {
        c.append(el("h3", { texto: formatar(T.acoes_do_projeto, { n: cartoes.length }) }));
        cartoes.forEach((a) => c.append(limparClone(a.cloneNode(true))));
      }
      return c;
    }

    function abrirJanela(li, estado) {
      const slug = slugDe(li);
      const ja = janelas.get(slug);
      if (ja) {
        if (ja.min) restaurar(ja);
        trazer(ja);
        ja.raiz.focus();
        return ja;
      }
      const nome = nomeDe(li);
      const idTit = "jan-" + slug + "-t";
      const btn = (rotulo, glifo, acao) => {
        const b = el("button", { type: "button", classe: "jb", "aria-label": rotulo, title: rotulo }, [
          el("span", { "aria-hidden": "true", texto: glifo }),
        ]);
        b.addEventListener("click", acao);
        return b;
      };
      const j = { slug, li, link: $(".nome a", li), nome, min: false, z: 0, geo: null, botaoMax: null, botaoTb: null };
      j.botaoMax = btn(T.maximizar, "\u25A1", () => alternarMax(j));
      const botoes = el("div", { classe: "jan-botoes" }, [
        btn(T.minimizar, "\u2013", () => minimizar(j)),
        j.botaoMax,
        btn(T.fechar, "\u2715", () => fechar(j)),
      ]);
      const titulo = el("div", { classe: "titulo jan-barra" }, [el("h2", { id: idTit, texto: nome }), botoes]);
      j.raiz = el("div", { classe: "janela jan-flutuante", role: "dialog", "aria-labelledby": idTit, tabindex: "-1" }, [
        titulo,
        montarCorpo(li, slug),
      ]);
      janelas.set(slug, j);
      corpo.append(j.raiz);
      trazer(j);

      const e = estado || {};
      if (e.w) j.raiz.style.width = Math.min(e.w, window.innerWidth) + "px";
      if (e.h) j.raiz.style.height = Math.min(e.h, window.innerHeight) + "px";
      const n = janelas.size - 1;
      posicionar(j, e.x !== undefined ? e.x : 80 + n * 28, e.y !== undefined ? e.y : 64 + n * 28);
      geometria(j);
      if (e.max) alternarMax(j);
      if (e.min) {
        minimizar(j, true);
      } else {
        animacao(j, "abrindo", () => {});
        if (!estado) j.raiz.focus();
      }

      j.raiz.addEventListener("pointerdown", () => trazer(j));
      titulo.addEventListener("pointerdown", (ev) => {
        if (ev.button !== 0 || ev.target.closest("button") || j.raiz.classList.contains("max")) return;
        const r = j.raiz.getBoundingClientRect();
        const dx = ev.clientX - r.left;
        const dy = ev.clientY - r.top;
        titulo.setPointerCapture(ev.pointerId);
        const mover = (m) => posicionar(j, m.clientX - dx, m.clientY - dy);
        const fim = () => {
          titulo.removeEventListener("pointermove", mover);
          titulo.removeEventListener("pointerup", fim);
          titulo.removeEventListener("pointercancel", fim);
        };
        titulo.addEventListener("pointermove", mover);
        titulo.addEventListener("pointerup", fim);
        titulo.addEventListener("pointercancel", fim);
      });
      j.raiz.addEventListener("keydown", (ev) => {
        const passo = { ArrowLeft: [-24, 0], ArrowRight: [24, 0], ArrowUp: [0, -24], ArrowDown: [0, 24] }[ev.key];
        if (!ev.altKey || !passo || j.raiz.classList.contains("max")) return;
        ev.preventDefault();
        const r = j.raiz.getBoundingClientRect();
        posicionar(j, r.left + passo[0], r.top + passo[1]);
      });
      return j;
    }

    function alternarMax(j) {
      const max = j.raiz.classList.toggle("max");
      const rotulo = max ? T.restaurar : T.maximizar;
      j.botaoMax.setAttribute("aria-label", rotulo);
      j.botaoMax.title = rotulo;
    }

    function minimizar(j, semFoco) {
      geometria(j);
      const concluir = () => {
        j.min = true;
        j.raiz.hidden = true;
        const b = el("button", { type: "button", classe: "jb tb-min", title: j.nome, "aria-label": formatar(T.janela_restaurar, { nome: j.nome }), texto: j.nome });
        b.addEventListener("click", () => restaurar(j));
        j.botaoTb = b;
        tbJanelas.append(b);
        if (!semFoco) b.focus();
      };
      if (semFoco) concluir();
      else animacao(j, "saindo", concluir);
    }

    function restaurar(j) {
      if (!j.min) return;
      j.min = false;
      j.raiz.hidden = false;
      if (j.botaoTb) j.botaoTb.remove();
      j.botaoTb = null;
      trazer(j);
      animacao(j, "abrindo", () => {});
      j.raiz.focus();
    }

    function fechar(j) {
      janelas.delete(j.slug);
      j.raiz.remove();
      if (j.botaoTb) j.botaoTb.remove();
      if (j.link.isConnected && !j.link.closest("[hidden]")) j.link.focus();
    }

    if (mesa) {
      mesa.addEventListener("click", (ev) => {
        if (suprimirClique) {
          ev.preventDefault();
          return;
        }
        const a = ev.target.closest(".nome a");
        if (!a || ev.button !== 0 || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey) return;
        ev.preventDefault();
        abrirJanela(a.closest("li"));
      });
    }

    // ------------------------------------------------------------ ordem dos ícones
    let suprimirClique = false;
    let btnRestaurarOrdem = null;
    if (mesa) {
      const idsPadrao = Array.from(mesa.children, (li) => li.id);
      const porId = (id) => document.getElementById(id);
      const ordemAtual = () => Array.from(mesa.children, (li) => li.id);
      const aplicarDOM = (ids) => {
        ids.forEach((id, i) => {
          const li = porId(id);
          if (li && mesa.children[i] !== li) mesa.insertBefore(li, mesa.children[i] || null);
        });
      };
      const animar = (mudar) => {
        if (reduzido()) {
          mudar();
          return;
        }
        const antes = new Map(Array.from(mesa.children, (li) => [li, li.getBoundingClientRect()]));
        mudar();
        for (const [li, r0] of antes) {
          const r1 = li.getBoundingClientRect();
          const dx = r0.left - r1.left;
          const dy = r0.top - r1.top;
          if (dx || dy) li.animate([{ transform: `translate(${dx}px,${dy}px)` }, { transform: "none" }], { duration: 160, easing: "ease-out" });
        }
      };
      const escondidosIds = () => new Set($$(":scope > li[hidden]", mesa).map((li) => li.id));
      const salvarOrdem = () => {
        local.gravar("ordem", ordemAtual());
        btnRestaurarOrdem.hidden = false;
      };

      btnRestaurarOrdem = el("button", { type: "button", classe: "jb", texto: T.restaurar_ordem });
      btnRestaurarOrdem.hidden = true;
      const filtros = $(".filtros");
      if (filtros) filtros.append(btnRestaurarOrdem);
      btnRestaurarOrdem.addEventListener("click", () => {
        local.apagar("ordem");
        animar(() => aplicarDOM(idsPadrao));
        btnRestaurarOrdem.hidden = true;
        anunciar(T.ordem_restaurada);
      });

      const salva = local.ler("ordem");
      if (Array.isArray(salva)) {
        aplicarDOM(aplicarOrdem(idsPadrao, salva));
        btnRestaurarOrdem.hidden = false;
      }

      for (const a of $$(".nome a", mesa)) a.setAttribute("draggable", "false");

      mesa.addEventListener("keydown", (ev) => {
        const a = ev.target.closest(".nome a");
        if (!a || !ev.altKey || (ev.key !== "ArrowLeft" && ev.key !== "ArrowRight")) return;
        ev.preventDefault();
        const li = a.closest("li");
        const nome = nomeDe(li);
        const r = moverOrdem(ordemAtual(), li.id, ev.key === "ArrowLeft" ? -1 : 1, escondidosIds());
        if (!r.moveu) {
          anunciar(formatar(ev.key === "ArrowLeft" ? T.ja_primeiro : T.ja_ultimo, { nome }));
          return;
        }
        animar(() => aplicarDOM(r.ids));
        a.focus();
        salvarOrdem();
        anunciar(formatar(T.movido, { nome, posicao: r.posicao, total: r.total }));
      });

      mesa.addEventListener("pointerdown", (ev) => {
        if (ev.button !== 0 || !ev.isPrimary || ev.pointerType === "touch" || ev.target.closest("button")) return;
        const li = ev.target.closest(".mesa > li");
        if (!li) return;
        const x0 = ev.clientX;
        const y0 = ev.clientY;
        let arrastando = false;
        const mover = (m) => {
          if (!arrastando) {
            if (Math.hypot(m.clientX - x0, m.clientY - y0) < 8) return;
            arrastando = true;
            li.classList.add("arrastando");
            mesa.classList.add("em-arraste");
          }
          const sob = document.elementFromPoint(m.clientX, m.clientY);
          const outro = sob && sob.closest(".mesa > li");
          if (!outro || outro === li || outro.parentNode !== mesa) return;
          const depois = li.compareDocumentPosition(outro) & Node.DOCUMENT_POSITION_FOLLOWING;
          animar(() => mesa.insertBefore(li, depois ? outro.nextSibling : outro));
        };
        const fim = () => {
          document.removeEventListener("pointermove", mover);
          document.removeEventListener("pointerup", fim);
          document.removeEventListener("pointercancel", fim);
          if (!arrastando) return;
          li.classList.remove("arrastando");
          mesa.classList.remove("em-arraste");
          suprimirClique = true;
          setTimeout(() => {
            suprimirClique = false;
          }, 0);
          salvarOrdem();
          const vis = ordemAtual().filter((id) => !escondidosIds().has(id));
          anunciar(formatar(T.movido, { nome: nomeDe(li), posicao: vis.indexOf(li.id) + 1, total: vis.length }));
        };
        document.addEventListener("pointermove", mover);
        document.addEventListener("pointerup", fim);
        document.addEventListener("pointercancel", fim);
      });
    }

    // ------------------------------------------------------------ esconder nesta máquina
    const itens = [];
    for (const art of $$("#acoes article.acao")) {
      const cod = $("p.mut code", art);
      const k = cod ? extrairChave(cod.textContent, T.cmd_ocultar) : "";
      if (!k) continue;
      const h4 = $("h4", art);
      const selo = $(".selo", h4);
      const rotulo = h4.textContent.replace(selo ? selo.textContent : "", "").trim();
      itens.push({ chave: "acao:" + k, el: art, rotulo, comando: cod.textContent.trim(), acao: true });
    }
    if (mesa) {
      for (const li of Array.from(mesa.children)) {
        const slug = slugDe(li);
        itens.push({ chave: "projeto:" + slug, el: li, rotulo: nomeDe(li), comando: formatar(T.cmd_ocultar, { chave: slug }), slug });
      }
    }
    const existentes = new Set(itens.map((i) => i.chave));
    const ocultos = new Set((local.ler("ocultos") || []).filter((k) => existentes.has(k)));
    const contadores = $$(".contadores .selo").map((s) => {
      const m = /^(.*?)\s+(\d+)$/.exec(s.textContent.trim());
      const g = ["critica", "aviso", "info"].find((x) => s.classList.contains("selo-" + x));
      return m && g ? { el: s, rotulo: m[1], g } : null;
    }).filter(Boolean);
    const chipAcoes = $("#acoes .chip");
    const tudoEscondido = el("span", { classe: "mut", texto: T.tudo_escondido });
    tudoEscondido.hidden = true;
    if ($(".contadores")) $(".contadores").append(tudoEscondido);

    function atualizarOcultos() {
      for (const i of itens) {
        const esc = ocultos.has(i.chave);
        i.el.hidden = esc;
        if (i.slug) {
          const linha = document.getElementById("detalhe-" + i.slug);
          if (linha) linha.hidden = esc;
          const j = janelas.get(i.slug);
          if (esc && j) fechar(j);
        }
      }
      const cartoes = $$("#acoes article.acao");
      let visiveisTotal = 0;
      for (const c of contadores) {
        const doG = cartoes.filter((a) => a.classList.contains("acao-" + c.g));
        const vis = doG.filter((a) => !a.hidden).length;
        visiveisTotal += vis;
        c.el.textContent = rotuloContador(c.rotulo, vis, doG.length - vis, T);
        c.el.hidden = vis === 0 && !(c.g === "critica" && doG.length > vis);
      }
      tudoEscondido.hidden = !contadores.length || contadores.some((c) => !c.el.hidden);
      if (chipAcoes) chipAcoes.textContent = String(cartoes.filter((a) => !a.hidden).length);
      for (const h3 of $$("#acoes .corpo > h3")) {
        const m = /^(.*) \((\d+)\)$/.exec(h3.textContent);
        if (!m) continue;
        let n = 0;
        for (let p = h3.nextElementSibling; p && p.tagName !== "H3"; p = p.nextElementSibling) {
          if (p.matches("article.acao") && !p.hidden) n += 1;
        }
        h3.textContent = m[1] + " (" + n + ")";
        h3.hidden = n === 0;
      }
      const n = ocultos.size;
      btnOcultos.hidden = n === 0;
      btnOcultos.textContent = n === 1 ? T.escondidos_um : formatar(T.escondidos_n, { n });
      if (popover) {
        if (n === 0) fecharPopover(true);
        else montarPopover();
      }
    }

    function salvarOcultos() {
      local.gravar("ocultos", Array.from(ocultos));
      atualizarOcultos();
    }

    for (const i of itens) {
      const b = el("button", { type: "button", classe: "jb btn-esconder", "aria-label": formatar(T.esconder_aria, { nome: i.rotulo }), texto: T.esconder });
      b.addEventListener("click", () => {
        ocultos.add(i.chave);
        salvarOcultos();
        anunciar(formatar(T.escondido_anuncio, { nome: i.rotulo }));
        btnOcultos.focus();
      });
      i.el.append(b);
    }

    function montarPopover() {
      const lista = el("ul", { classe: "lista-ocultos" });
      for (const i of itens.filter((x) => ocultos.has(x.chave))) {
        const mostrar = el("button", { type: "button", classe: "jb", "aria-label": formatar(T.mostrar_aria, { nome: i.rotulo }), texto: T.mostrar });
        mostrar.addEventListener("click", () => {
          ocultos.delete(i.chave);
          salvarOcultos();
          anunciar(formatar(T.mostrado_anuncio, { nome: i.rotulo }));
        });
        lista.append(el("li", {}, [el("strong", { texto: i.rotulo }), " ", mostrar, el("br"), T.ocultar_de_vez + " ", el("code", { texto: i.comando })]));
      }
      const todos = el("button", { type: "button", classe: "jb", texto: T.mostrar_todos });
      todos.addEventListener("click", () => {
        ocultos.clear();
        salvarOcultos();
        anunciar(T.todos_mostrados);
      });
      const fecharB = el("button", { type: "button", classe: "jb", texto: T.fechar });
      fecharB.addEventListener("click", () => fecharPopover(true));
      popover.replaceChildren(
        el("h2", { id: "pop-ocultos-t", texto: T.ocultos_titulo }),
        el("p", { texto: T.ocultos_aviso }),
        lista,
        el("p", {}, [todos, " ", fecharB])
      );
    }

    function abrirPopover() {
      if (popover) return fecharPopover(true);
      popover = el("div", { classe: "janela pop-ocultos", role: "dialog", "aria-labelledby": "pop-ocultos-t", tabindex: "-1" });
      corpo.append(popover);
      btnOcultos.setAttribute("aria-expanded", "true");
      montarPopover();
      popover.focus();
    }

    function fecharPopover(devolverFoco) {
      if (!popover) return;
      popover.remove();
      popover = null;
      btnOcultos.setAttribute("aria-expanded", "false");
      if (devolverFoco) (btnOcultos.hidden ? corpo : btnOcultos).focus();
    }
    btnOcultos.addEventListener("click", abrirPopover);
    document.addEventListener("pointerdown", (ev) => {
      if (popover && !popover.contains(ev.target) && !btnOcultos.contains(ev.target)) fecharPopover(false);
    });

    // ------------------------------------------------------------ busca rápida
    function itensBusca() {
      const lista = [];
      if (mesa) {
        for (const li of Array.from(mesa.children)) {
          if (li.hidden) continue;
          lista.push({ tipo: T.busca_projeto, rotulo: nomeDe(li), extra: li.getAttribute("title") || "", li });
        }
      }
      for (const a of $$(".barra nav a")) {
        lista.push({ tipo: T.busca_secao, rotulo: a.textContent, extra: "", secao: a.getAttribute("href").slice(1) });
      }
      return lista;
    }

    function abrirBusca() {
      if (busca) return;
      const anterior = document.activeElement;
      const todos = itensBusca();
      let resultados = [];
      let sel = 0;
      const campo = el("input", {
        type: "search", id: "busca-campo", role: "combobox", autocomplete: "off", "aria-autocomplete": "list",
        "aria-expanded": "true", "aria-controls": "busca-lista",
      });
      const lista = el("ul", { id: "busca-lista", classe: "busca-lista", role: "listbox", "aria-label": T.busca_titulo });
      const contagem = el("p", { classe: "so-leitor", "aria-live": "polite" });
      const fecharB = el("button", { type: "button", classe: "jb", texto: T.busca_fechar });
      const caixa = el("div", { classe: "janela busca", role: "dialog", "aria-modal": "true", "aria-labelledby": "busca-t" }, [
        el("h2", { id: "busca-t", texto: T.busca_titulo }),
        el("label", { for: "busca-campo", texto: T.busca_rotulo }),
        campo, lista, contagem, el("p", {}, [fecharB]),
      ]);
      const fundo = el("div", { classe: "busca-fundo" }, [caixa]);
      busca = { fundo, anterior };

      function desenhar() {
        resultados = filtrarBusca(todos, campo.value);
        sel = Math.min(sel, Math.max(0, resultados.length - 1));
        lista.replaceChildren(...resultados.map((r, i) => {
          const li = el("li", { id: "busca-op-" + i, role: "option", "aria-selected": String(i === sel) }, [
            el("span", { texto: r.rotulo }), el("span", { classe: "mut", texto: r.tipo }),
          ]);
          li.addEventListener("click", () => escolher(r));
          return li;
        }));
        if (resultados.length) campo.setAttribute("aria-activedescendant", "busca-op-" + sel);
        else campo.removeAttribute("aria-activedescendant");
        contagem.textContent = !resultados.length ? T.busca_nenhum : resultados.length === 1 ? T.busca_um : formatar(T.busca_n, { n: resultados.length });
      }
      function mover(d) {
        if (!resultados.length) return;
        sel = (sel + d + resultados.length) % resultados.length;
        $$("[role=option]", lista).forEach((o, i) => o.setAttribute("aria-selected", String(i === sel)));
        campo.setAttribute("aria-activedescendant", "busca-op-" + sel);
        const o = document.getElementById("busca-op-" + sel);
        if (o) o.scrollIntoView({ block: "nearest" });
      }
      function escolher(r) {
        fecharBusca(false);
        if (r.li) {
          abrirJanela(r.li);
        } else {
          const alvo = document.getElementById(r.secao);
          if (!alvo) return;
          alvo.scrollIntoView({ behavior: reduzido() ? "auto" : "smooth" });
          alvo.setAttribute("tabindex", "-1");
          alvo.focus({ preventScroll: true });
        }
      }
      campo.addEventListener("input", () => {
        sel = 0;
        desenhar();
      });
      fundo.addEventListener("pointerdown", (ev) => {
        if (ev.target === fundo) fecharBusca(true);
      });
      fecharB.addEventListener("click", () => fecharBusca(true));
      caixa.addEventListener("keydown", (ev) => {
        if (ev.key === "ArrowDown") { ev.preventDefault(); mover(1); }
        else if (ev.key === "ArrowUp") { ev.preventDefault(); mover(-1); }
        else if (ev.key === "Enter" && ev.target === campo) { ev.preventDefault(); if (resultados[sel]) escolher(resultados[sel]); }
        else if (ev.key === "Tab") {
          ev.preventDefault();
          (ev.target === campo ? fecharB : campo).focus();
        }
      });
      corpo.append(fundo);
      desenhar();
      campo.focus();
    }

    function fecharBusca(devolverFoco) {
      if (!busca) return;
      const { fundo, anterior } = busca;
      busca = null;
      fundo.remove();
      if (devolverFoco && anterior && anterior.isConnected) anterior.focus();
    }
    btnBusca.addEventListener("click", abrirBusca);

    // ------------------------------------------------------------ teclado global
    const digitando = (n) => n && (n.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(n.tagName));
    document.addEventListener("keydown", (ev) => {
      if (ev.defaultPrevented) return;
      if (ev.key === "Escape") {
        if (busca) fecharBusca(true);
        else if (popover) fecharPopover(true);
        else {
          const j = janelaDaFrente();
          if (j) fechar(j);
        }
        return;
      }
      if (busca) return;
      const atalho = (ev.ctrlKey || ev.metaKey) && !ev.altKey && ev.key.toLowerCase() === "k";
      const barraKey = ev.key === "/" && !ev.ctrlKey && !ev.metaKey && !ev.altKey && !digitando(ev.target);
      if (atalho || barraKey) {
        ev.preventDefault();
        abrirBusca();
      }
    });

    // ------------------------------------------------------------ idade dos dados
    const topo = $(".barra header > p.mut");
    const tempo = topo && $("time", topo);
    if (tempo) {
      const idade = el("span", { classe: "idade-js" });
      tempo.after(idade);
      const gerado = tempo.getAttribute("datetime");
      const atualizar = () => {
        const agora = Date.now();
        const txt = idadeTexto(gerado, agora, T);
        idade.textContent = txt ? " (" + txt + ")" : "";
        selosAntigos.hidden = !dadosAntigos(gerado, agora);
      };
      atualizar();
      setInterval(atualizar, 30000);
    }

    // ------------------------------------------------------------ recarregar sozinho
    let pausado = local.ler("auto") === "pausada";
    function rotuloAuto() {
      btnAuto.textContent = pausado ? T.auto_pausada : T.auto_ligada;
      btnAuto.title = T.auto_title;
    }
    rotuloAuto();
    btnAuto.addEventListener("click", () => {
      pausado = !pausado;
      local.gravar("auto", pausado ? "pausada" : "ligada");
      rotuloAuto();
    });

    function estadoAtual() {
      const marcado = $("input[name=filtro]:checked");
      return {
        janelas: [...janelas.values()].sort((a, b) => a.z - b.z).map((j) => ({ slug: j.slug, ...geometria(j), min: j.min, max: j.raiz.classList.contains("max") })),
        filtro: marcado ? marcado.value : null,
        rolagem: window.scrollY,
      };
    }
    setInterval(() => {
      const foco = document.activeElement;
      const pode = deveRecarregar({
        visivel: document.visibilityState === "visible",
        pausado,
        janelasAbertas: [...janelas.values()].some((j) => !j.min),
        caixaAberta: Boolean(busca || popover),
        focoEmJanela: Boolean(foco && foco.closest && foco.closest(".jan-flutuante")),
      });
      if (!pode) return;
      sessao.gravar("estado", estadoAtual());
      location.reload();
    }, 300000);

    // ------------------------------------------------------------ restaurar estado, ?abrir=
    atualizarOcultos();
    const salvo = sessao.ler("estado");
    if (salvo) {
      sessao.apagar("estado");
      const radio = salvo.filtro && $('input[name=filtro][value="' + salvo.filtro + '"]');
      if (radio) radio.checked = true;
      for (const e of salvo.janelas || []) {
        const li = document.getElementById("projeto-" + e.slug);
        if (li && !li.hidden) abrirJanela(li, e);
      }
      if (typeof salvo.rolagem === "number") window.scrollTo(0, salvo.rolagem);
    }
    const pedido = new URLSearchParams(location.search).get("abrir");
    if (pedido && mesa) {
      const alvo = pedido.toLowerCase();
      const li = Array.from(mesa.children).find((x) => x.id === "projeto-" + alvo || nomeDe(x).toLowerCase() === alvo);
      if (li && !li.hidden) abrirJanela(li);
    }
  }

  if (typeof document !== "undefined") iniciar();
})();
