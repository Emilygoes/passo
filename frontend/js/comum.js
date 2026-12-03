// Funções usadas por todas as páginas.
const $ = id => document.getElementById(id);
const fmt = n => Math.round(n).toLocaleString("pt-BR");
const dec = (n, casas = 1) => Number(n).toLocaleString("pt-BR", { maximumFractionDigits: casas });
const brData = iso => iso.slice(0, 10).split("-").reverse().join("/");

// Data de hoje no fuso do computador (AAAA-MM-DD)
function hoje() {
  const d = new Date();
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 10);
}

// Lê um campo numérico: devolve null se estiver vazio
function num(id) {
  const v = $(id).value.trim();
  return v === "" ? null : Number(v.replace(",", "."));
}

// Mostra uma mensagem de erro (ou de sucesso, se ok = true) no parágrafo do id
function dizer(id, texto, ok = false) {
  const m = $(id);
  m.textContent = texto;
  m.className = "msg" + (ok ? " ok" : "");
}

// Tema (claro/escuro) e cor de fundo vêm do perfil
function aplicarAparencia(p) {
  document.documentElement.dataset.tema = p.tema;
  document.documentElement.dataset.cor = p.cor_fundo;
}

// Uma linha de lista: título, detalhe e botões [["Rótulo", função], ...]
function criarItem(titulo, detalhe, acoes = []) {
  const linha = document.createElement("div");
  linha.className = "li";
  const a = document.createElement("span");
  a.textContent = titulo;
  const b = document.createElement("span");
  b.className = "peq";
  b.textContent = detalhe;
  const c = document.createElement("span");
  c.className = "acoes";
  acoes.forEach(([rotulo, fn]) => {
    const bt = document.createElement("button");
    bt.type = "button";
    bt.className = "bt gh mini";
    bt.textContent = rotulo;
    bt.onclick = e => { e.stopPropagation(); fn(); };
    c.append(bt);
  });
  linha.append(a, b, c);
  return linha;
}

// Começo de toda página interna: exige login, carrega o perfil e aplica a aparência
async function iniciarPagina() {
  if (!getToken()) { location.href = "index.html"; return null; }
  try {
    const perfil = await api("/perfil");
    aplicarAparencia(perfil);
    if ($("sair")) $("sair").onclick = sair;
    return perfil;
  } catch (e) {
    document.body.insertAdjacentHTML("afterbegin", '<p class="msg" style="padding:16px"></p>');
    document.querySelector("body > p.msg").textContent = e.message;
    return null;
  }
}
