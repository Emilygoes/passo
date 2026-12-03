// T01 e T02: criar conta, entrar e dados opcionais
if (getToken()) location.href = "resumo.html";

const telas = ["cadastro", "entrar", "dados"];
function ver(nome) { telas.forEach(t => { $("tela-" + t).hidden = t !== nome; }); }
$("ir-entrar").onclick = e => { e.preventDefault(); ver("entrar"); };
$("ir-cadastro").onclick = e => { e.preventDefault(); ver("cadastro"); };
$("voltar").onclick = e => { e.preventDefault(); ver("cadastro"); };

$("form-entrar").onsubmit = async e => {
  e.preventDefault();
  dizer("msg-entrar", "");
  const email = $("e-email").value.trim(), senha = $("e-senha").value;
  if (!email || !senha) return dizer("msg-entrar", "Preencha o e-mail e a senha.");
  try {
    const r = await api("/auth/login", { metodo: "POST", corpo: { email, senha }, auth: false });
    setToken(r.token);
    location.href = "resumo.html";
  } catch (err) { dizer("msg-entrar", err.message); }
};

let pendente = null; // nome, e-mail e senha, até concluir a tela 2
$("form-cadastro").onsubmit = e => {
  e.preventDefault();
  const nome = $("c-nome").value.trim(), email = $("c-email").value.trim(), senha = $("c-senha").value;
  if (!nome) return dizer("msg-cadastro", "Digite seu nome.");
  if (!/^\S+@\S+\.\S+$/.test(email)) return dizer("msg-cadastro", "Digite um e-mail válido.");
  if (senha.length < 8) return dizer("msg-cadastro", "A senha precisa ter no mínimo 8 caracteres.");
  pendente = { nome, email, senha };
  dizer("msg-cadastro", "");
  ver("dados");
};

async function concluir(pular) {
  dizer("msg-dados", "");
  const corpo = { ...pendente };
  if (!pular) {
    if ($("d-sexo").value) corpo.sexo = $("d-sexo").value;
    const peso = num("d-peso"), altura = num("d-altura");
    if (peso !== null) corpo.peso_kg = peso;
    if (altura !== null) corpo.altura_cm = Math.round(altura);
    if ($("d-nasc").value) corpo.data_nascimento = $("d-nasc").value;
  }
  try {
    const r = await api("/auth/cadastro", { metodo: "POST", corpo, auth: false });
    setToken(r.token);
    location.href = "resumo.html";
  } catch (err) { dizer("msg-dados", err.message); }
}
$("form-dados").onsubmit = e => { e.preventDefault(); concluir(false); };
$("pular").onclick = () => concluir(true);
