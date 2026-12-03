// T04: alimentos (com busca) e água
(async () => {
  const perfil = await iniciarPagina();
  if (!perfil) return;
  const ROTULOS = { cafe: "Café da manhã", almoco: "Almoço", jantar: "Jantar", lanche: "Lanche" };
  let escolhido = null;   // { id_alimento } ou { externo: true, id_externo }, mais nome e kcal_100g
  let editandoRef = null, editandoAgua = null;

  const dia = () => $("dia").value || hoje();
  [$("dia"), $("r-data"), $("w-data")].forEach(c => { c.value = hoje(); c.max = hoje(); });
  $("dia").onchange = () => {
    if (!$("dia").value) return;
    $("r-data").value = $("w-data").value = $("dia").value;
    carregar().catch(err => dizer("msg-refeicao", err.message));
  };

  // ---------- busca de alimento ----------
  async function buscar() {
    const q = $("busca").value.trim();
    if (q.length < 2) { $("aviso-busca").textContent = "Digite pelo menos 2 letras."; return; }
    $("aviso-busca").textContent = "Buscando...";
    try {
      const r = await api("/alimentos/buscar?q=" + encodeURIComponent(q));
      $("aviso-busca").textContent = r.aviso || "";
      const caixa = $("resultados");
      caixa.replaceChildren();
      r.resultados.forEach(a => {
        const origem = a.externo ? " (API)" : a.fonte === "usuario" ? " (seu)" : "";
        const linha = criarItem(a.nome, `${fmt(a.kcal_100g)} kcal/100 g${origem}`);
        linha.onclick = () => escolher(a);
        caixa.append(linha);
      });
      caixa.hidden = r.resultados.length === 0;
    } catch (err) { $("aviso-busca").textContent = err.message; }
  }
  $("btn-buscar").onclick = buscar;
  $("busca").onkeydown = e => { if (e.key === "Enter") { e.preventDefault(); buscar(); } };

  function escolher(a) {
    escolhido = a.externo
      ? { externo: true, id_externo: a.id_externo, nome: a.nome, kcal_100g: a.kcal_100g }
      : { id_alimento: a.id_alimento, nome: a.nome, kcal_100g: a.kcal_100g };
    const box = $("escolhido");
    box.textContent = `Selecionado: ${a.nome}` + (a.kcal_100g != null ? ` (${fmt(a.kcal_100g)} kcal por 100 g)` : "");
    box.hidden = false;
    $("resultados").hidden = true;
  }

  // ---------- alimento próprio ----------
  $("btn-proprio").onclick = e => { e.preventDefault(); $("form-proprio").hidden = !$("form-proprio").hidden; };
  $("form-proprio").onsubmit = async e => {
    e.preventDefault();
    const nome = $("o-nome").value.trim(), kcal = num("o-kcal");
    if (!nome) return dizer("msg-proprio", "Digite o nome do alimento.");
    if (kcal === null || !(kcal >= 0 && kcal <= 1000)) return dizer("msg-proprio", "Informe as kcal por 100 g (de 0 a 1.000).");
    try {
      const r = await api("/alimentos", { metodo: "POST", corpo: { nome, kcal_100g: kcal } });
      escolher({ id_alimento: r.id_alimento, nome, kcal_100g: kcal });
      $("o-nome").value = ""; $("o-kcal").value = "";
      dizer("msg-proprio", "Alimento cadastrado e selecionado.", true);
    } catch (err) { dizer("msg-proprio", err.message); }
  };

  // ---------- registrar / editar alimento do dia ----------
  function limparRef() {
    editandoRef = null; escolhido = null;
    $("escolhido").hidden = true; $("r-g").value = ""; $("r-data").value = dia();
    $("r-go").textContent = "Salvar alimento"; $("titulo-alimento").textContent = "Registrar alimento";
    $("r-cancelar").hidden = true;
  }
  $("form-refeicao").onsubmit = async e => {
    e.preventDefault();
    dizer("msg-refeicao", "");
    if (!escolhido) return dizer("msg-refeicao", "Busque e escolha um alimento (ou cadastre o seu).");
    const g = num("r-g"), data = $("r-data").value;
    if (!(g > 0)) return dizer("msg-refeicao", "Informe a quantidade em gramas.");
    if (!data || data > hoje()) return dizer("msg-refeicao", "Escolha uma data de hoje ou anterior.");
    try {
      let id = escolhido.id_alimento;
      if (escolhido.externo) id = (await api("/alimentos/externo", { metodo: "POST", corpo: { id_externo: escolhido.id_externo } })).id_alimento;
      const corpo = { id_alimento: id, quantidade_g: g, refeicao: $("r-ref").value, data };
      if (editandoRef) await api("/refeicoes/" + editandoRef, { metodo: "PUT", corpo });
      else await api("/refeicoes", { metodo: "POST", corpo });
      limparRef();
      dizer("msg-refeicao", "Alimento salvo.", true);
      await carregar();
    } catch (err) { dizer("msg-refeicao", err.message); }
  };
  $("r-cancelar").onclick = () => { limparRef(); dizer("msg-refeicao", ""); };

  function editarRef(r) {
    editandoRef = r.id_registro;
    escolhido = { id_alimento: r.id_alimento, nome: r.nome };
    $("escolhido").textContent = "Selecionado: " + r.nome; $("escolhido").hidden = false;
    $("r-g").value = r.quantidade_g; $("r-ref").value = r.refeicao; $("r-data").value = r.data_hora.slice(0, 10);
    $("r-go").textContent = "Atualizar alimento"; $("titulo-alimento").textContent = "Editar registro de alimento";
    $("r-cancelar").hidden = false;
    $("r-g").focus();
  }

  // ---------- água ----------
  function limparAgua() {
    editandoAgua = null; $("w-ml").value = ""; $("w-data").value = dia();
    $("w-go").textContent = "Salvar água"; $("titulo-agua").textContent = "Água"; $("w-cancelar").hidden = true;
  }
  async function salvarAgua(ml) {
    dizer("msg-agua", "");
    const data = $("w-data").value;
    if (!Number.isInteger(ml) || ml < 50 || ml > 2000) return dizer("msg-agua", "Informe de 50 a 2.000 ml por registro.");
    if (!data || data > hoje()) return dizer("msg-agua", "Escolha uma data de hoje ou anterior.");
    try {
      const corpo = { quantidade_ml: ml, data };
      if (editandoAgua) await api("/agua/" + editandoAgua, { metodo: "PUT", corpo });
      else await api("/agua", { metodo: "POST", corpo });
      limparAgua();
      dizer("msg-agua", "Água salva.", true);
      await carregar();
    } catch (err) { dizer("msg-agua", err.message); }
  }
  $("form-agua").onsubmit = e => { e.preventDefault(); salvarAgua(num("w-ml")); };
  document.querySelectorAll("[data-ml]").forEach(b => b.onclick = () => { editandoAgua = null; salvarAgua(Number(b.dataset.ml)); });
  $("w-cancelar").onclick = () => { limparAgua(); dizer("msg-agua", ""); };

  // ---------- listas ----------
  async function carregar() {
    const [ref, agua] = await Promise.all([api("/refeicoes?data=" + dia()), api("/agua?data=" + dia())]);
    $("total-kcal").textContent = fmt(ref.total_kcal) + " kcal";
    const caixa = $("lista-refeicoes");
    caixa.replaceChildren();
    if (!ref.registros.length) caixa.innerHTML = '<p class="vazio">Nenhum alimento registrado neste dia.</p>';
    ref.registros.forEach(r => caixa.append(criarItem(
      `${ROTULOS[r.refeicao]}: ${r.nome}, ${fmt(r.quantidade_g)} g`, `${fmt(r.kcal)} kcal`,
      [["Editar", () => editarRef(r)], ["Excluir", async () => {
        if (!confirm("Excluir este alimento do dia?")) return;
        try { await api("/refeicoes/" + r.id_registro, { metodo: "DELETE" }); await carregar(); }
        catch (err) { dizer("msg-refeicao", err.message); }
      }]])));

    $("total-agua").textContent = fmt(agua.total_ml) + " ml";
    const lista = $("lista-agua");
    lista.replaceChildren();
    agua.registros.forEach(a => lista.append(criarItem(
      `${fmt(a.quantidade_ml)} ml`, a.data_hora.slice(11, 16),
      [["Editar", () => { editandoAgua = a.id_agua; $("w-ml").value = a.quantidade_ml; $("w-data").value = a.data_hora.slice(0, 10);
                          $("w-go").textContent = "Atualizar água"; $("titulo-agua").textContent = "Editar registro de água";
                          $("w-cancelar").hidden = false; $("w-ml").focus(); }],
       ["Excluir", async () => {
         if (!confirm("Excluir este registro de água?")) return;
         try { await api("/agua/" + a.id_agua, { metodo: "DELETE" }); await carregar(); }
         catch (err) { dizer("msg-agua", err.message); }
       }]])));
  }

  carregar().catch(err => dizer("msg-refeicao", err.message));
})();
