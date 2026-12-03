// T06: meu peso, meta e progresso
(async () => {
  const perfil = await iniciarPagina();
  if (!perfil) return;
  let grafico = null, meta = null;
  $("k-data").value = hoje();
  $("k-data").max = hoje();

  async function carregar() {
    const d = await api("/peso");
    meta = d.meta_peso_kg;
    $("peso-atual").textContent = d.peso_atual !== null ? dec(d.peso_atual) + " kg" : "-";
    $("meta-valor").textContent = meta !== null ? dec(meta) + " kg" : "sem meta";
    $("m-meta").value = meta !== null ? meta : "";

    if (d.peso_atual === null) {
      $("prog-texto").textContent = "Registre seu peso para começar";
      $("prog-frase").textContent = "";
    } else if (meta === null) {
      $("prog-texto").textContent = dec(d.peso_atual) + " kg";
      $("prog-frase").textContent = "Defina uma meta para acompanhar o progresso.";
    } else {
      $("prog-texto").textContent = `${dec(d.peso_atual)} de ${dec(meta)} kg`;
      $("prog-frase").textContent = d.meta_atingida
        ? "Meta atingida! Parabéns pelo caminho percorrido."
        : `Você saiu de ${dec(d.peso_inicial)} kg e já percorreu ${d.progresso_pct}% do caminho.`;
    }
    $("prog-barra").style.width = (meta !== null ? d.progresso_pct : 0) + "%";

    desenhar(d.registros);

    const lista = $("lista-peso");
    lista.replaceChildren();
    if (!d.registros.length) lista.innerHTML = '<p class="vazio">Nenhum peso registrado ainda.</p>';
    [...d.registros].reverse().forEach(r => lista.append(criarItem(
      `${dec(r.peso_kg)} kg`, brData(r.data_registro),
      [["Editar", () => { $("k-peso").value = r.peso_kg; $("k-data").value = r.data_registro; $("k-peso").focus(); }],
       ["Excluir", async () => {
         if (!confirm("Excluir este registro de peso?")) return;
         try { await api("/peso/" + r.id_peso, { metodo: "DELETE" }); await carregar(); }
         catch (err) { dizer("msg-peso", err.message); }
       }]])));
  }

  function desenhar(registros) {
    if (typeof Chart === "undefined") { $("grafico-aviso").textContent = "Não foi possível carregar a biblioteca de gráficos (precisa de internet)."; return; }
    $("grafico-aviso").textContent = registros.length ? "" : "Ainda não há pesos registrados.";
    const cor = getComputedStyle(document.documentElement).getPropertyValue("--primary").trim();
    const conjuntos = [{ label: "Peso (kg)", data: registros.map(r => r.peso_kg), borderColor: cor, backgroundColor: cor, tension: 0.2 }];
    if (meta !== null) conjuntos.push({ label: "Meta", data: registros.map(() => meta), borderColor: "#2A6FC4", borderDash: [6, 5], pointRadius: 0 });
    if (grafico) grafico.destroy();
    grafico = new Chart($("grafico"), {
      type: "line",
      data: { labels: registros.map(r => brData(r.data_registro)), datasets: conjuntos },
      options: { maintainAspectRatio: false }
    });
  }

  $("form-peso").onsubmit = async e => {
    e.preventDefault();
    dizer("msg-peso", "");
    const peso = num("k-peso"), data = $("k-data").value;
    if (peso === null || !(peso >= 20 && peso <= 300)) return dizer("msg-peso", "O peso deve ficar entre 20 e 300 kg.");
    if (!data || data > hoje()) return dizer("msg-peso", "Escolha uma data de hoje ou anterior.");
    try {
      await api("/peso", { metodo: "POST", corpo: { peso_kg: peso, data } });
      $("k-peso").value = "";
      dizer("msg-peso", "Peso registrado.", true);
      await carregar();
    } catch (err) { dizer("msg-peso", err.message); }
  };

  $("btn-meta").onclick = () => { $("form-meta").hidden = !$("form-meta").hidden; };
  async function salvarMeta(valor) {
    dizer("msg-meta", "");
    try {
      const r = await api("/peso/meta", { metodo: "PUT", corpo: { meta_peso_kg: valor } });
      dizer("msg-meta", r.mensagem, true);
      await carregar();
    } catch (err) { dizer("msg-meta", err.message); }
  }
  $("form-meta").onsubmit = e => {
    e.preventDefault();
    const v = num("m-meta");
    if (v === null || !(v >= 20 && v <= 300)) return dizer("msg-meta", "A meta deve ficar entre 20 e 300 kg.");
    salvarMeta(v);
  };
  $("remover-meta").onclick = () => salvarMeta(null);

  carregar().catch(err => dizer("msg-peso", err.message));
})();
