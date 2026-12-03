// T05: perfil, aparência, senha e exclusão da conta
(async () => {
  const perfil = await iniciarPagina();
  if (!perfil) return;

  function preencher(p) {
    $("f-nome").value = p.nome; $("f-email").value = p.email;
    $("p-sexo").value = p.sexo || ""; $("p-altura").value = p.altura_cm || "";
    $("p-nasc").value = p.data_nascimento || ""; $("p-meta").value = p.meta_kcal_dia || "";
    document.querySelectorAll("#grupo-tema button").forEach(b => b.classList.toggle("on", b.dataset.tema === p.tema));
    document.querySelectorAll("#grupo-cor button").forEach(b => b.classList.toggle("on", b.dataset.cor === p.cor_fundo));
  }
  preencher(perfil);

  // Salva campos do perfil e mostra a mensagem no parágrafo indicado
  async function salvar(corpo, idMsg) {
    try {
      const novo = await api("/perfil", { metodo: "PUT", corpo });
      aplicarAparencia(novo);
      preencher(novo);
      dizer(idMsg, "Salvo.", true);
    } catch (err) { dizer(idMsg, err.message); }
  }

  $("form-conta").onsubmit = e => {
    e.preventDefault();
    const nome = $("f-nome").value.trim(), email = $("f-email").value.trim();
    if (!nome) return dizer("msg-conta", "Digite seu nome.");
    if (!/^\S+@\S+\.\S+$/.test(email)) return dizer("msg-conta", "Digite um e-mail válido.");
    salvar({ nome, email }, "msg-conta");
  };

  $("form-dados").onsubmit = e => {
    e.preventDefault();
    const altura = num("p-altura"), meta = num("p-meta"), nasc = $("p-nasc").value;
    if (altura !== null && !(altura >= 100 && altura <= 250)) return dizer("msg-dados", "A altura deve ficar entre 100 e 250 cm.");
    if (meta !== null && !(meta >= 500 && meta <= 10000)) return dizer("msg-dados", "A meta deve ficar entre 500 e 10.000 kcal.");
    if (nasc && nasc > hoje()) return dizer("msg-dados", "A data de nascimento não pode ser futura.");
    salvar({ sexo: $("p-sexo").value || null, altura_cm: altura === null ? null : Math.round(altura),
             data_nascimento: nasc || null, meta_kcal_dia: meta === null ? null : Math.round(meta) }, "msg-dados");
  };

  $("grupo-tema").onclick = e => { if (e.target.dataset.tema) salvar({ tema: e.target.dataset.tema }, "msg-conta"); };
  $("grupo-cor").onclick = e => { if (e.target.dataset.cor) salvar({ cor_fundo: e.target.dataset.cor }, "msg-conta"); };

  $("btn-sair").onclick = sair;
  $("trocar").onclick = e => { e.preventDefault(); sair(); };

  $("btn-senha").onclick = () => { $("form-senha").hidden = !$("form-senha").hidden; };
  $("form-senha").onsubmit = async e => {
    e.preventDefault();
    const atual = $("s-atual").value, nova = $("s-nova").value;
    if (!atual) return dizer("msg-senha", "Digite a senha atual.");
    if (nova.length < 8) return dizer("msg-senha", "A nova senha precisa ter no mínimo 8 caracteres.");
    try {
      await api("/perfil/senha", { metodo: "PUT", corpo: { senha_atual: atual, nova_senha: nova } });
      $("s-atual").value = ""; $("s-nova").value = "";
      dizer("msg-senha", "Senha alterada.", true);
    } catch (err) { dizer("msg-senha", err.message); }
  };

  $("btn-excluir").onclick = () => { $("form-excluir").hidden = !$("form-excluir").hidden; };
  $("form-excluir").onsubmit = async e => {
    e.preventDefault();
    const senha = $("x-senha").value;
    if (!senha) return dizer("msg-excluir", "Digite sua senha para confirmar.");
    if (!confirm("Tem certeza? A conta e todos os registros serão apagados.")) return;
    try {
      await api("/perfil", { metodo: "DELETE", corpo: { senha } });
      sair();
    } catch (err) { dizer("msg-excluir", err.message); }
  };
})();
