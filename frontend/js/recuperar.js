// Recuperação de senha: pedir o link (sem ?codigo) ou criar a nova senha (com ?codigo)
const codigo = new URLSearchParams(location.search).get("codigo");
if (codigo) { $("tela-pedir").hidden = true; $("tela-nova").hidden = false; }

$("form-pedir").onsubmit = async e => {
  e.preventDefault();
  const email = $("r-email").value.trim();
  if (!/^\S+@\S+\.\S+$/.test(email)) return dizer("msg-pedir", "Digite um e-mail válido.");
  try {
    const r = await api("/auth/recuperar", { metodo: "POST", auth: false,
  corpo: { email, site: location.origin + location.pathname.replace(/[^/]*$/, "") } });
  } catch (err) { dizer("msg-pedir", err.message); }
};

$("form-nova").onsubmit = async e => {
  e.preventDefault();
  const nova = $("n-senha").value;
  if (nova.length < 8) return dizer("msg-nova", "A senha precisa ter no mínimo 8 caracteres.");
  try {
    const r = await api("/auth/redefinir", { metodo: "POST", corpo: { codigo, nova_senha: nova }, auth: false });
    dizer("msg-nova", r.mensagem + " Voltando para a tela de entrada...", true);
    setTimeout(() => { location.href = "index.html"; }, 2000);
  } catch (err) { dizer("msg-nova", err.message); }
};
