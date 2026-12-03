// T03: resumo do dia, registro de passos e histórico
(async () => {
  const perfil = await iniciarPagina();
  if (!perfil) return;
  let periodo = "semana", grafico = null, editando = null;

  $("data-hoje").textContent = new Date().toLocaleDateString("pt-BR", { weekday: "long", day: "numeric", month: "long" });
  $("p-data").max = hoje();
  limpar();

  function limpar() {
    editando = null;
    $("p-qtd").value = ""; $("p-dur").value = ""; $("p-data").value = hoje();
    $("p-go").textContent = "Salvar passos";
    $("titulo-passos").textContent = "Registrar passos";
    $("p-cancelar").hidden = true;
  }

  async function carregarResumo() {
    const r = await api("/resumo?data=" + hoje());
    $("s-in").textContent = fmt(r.kcal_consumidas);
    $("s-out").textContent = fmt(r.gasto_total);
    $("s-net").textContent = (r.saldo > 0 ? "+" : "") + fmt(r.saldo);
    $("s-aviso").textContent = r.aviso || "";
    $("t-passos").textContent = fmt(r.passos);
    $("t-km").textContent = dec(r.distancia_km, 2) + " km";
    $("t-min").textContent = fmt(r.tempo_min) + " min";
    $("t-kcal").textContent = fmt(r.kcal_caminhada) + " kcal";
  }

  function rotulo(chave, p) {
    if (p === "dia") return brData(chave).slice(0, 5);
    if (p === "semana") return "sem. " + brData(chave).slice(0, 5);
    if (p === "mes") return chave.slice(5) + "/" + chave.slice(0, 4);
    return chave;
  }

  async function carregarGrafico() {
    const linhas = (await api("/passos/historico?periodo=" + periodo)).reverse();
    if (typeof Chart === "undefined") { $("grafico-aviso").textContent = "Não foi possível carregar a biblioteca de gráficos (precisa de internet)."; return; }
    $("grafico-aviso").textContent = linhas.length ? "" : "Ainda não há passos registrados.";
    const cor = getComputedStyle(document.documentElement).getPropertyValue("--primary").trim();
    if (grafico) grafico.destroy();
    grafico = new Chart($("grafico"), {
      type: "bar",
      data: { labels: linhas.map(l => rotulo(l.chave, periodo)),
              datasets: [{ label: "Passos", data: linhas.map(l => l.passos), backgroundColor: cor, borderRadius: 6 }] },
      options: { maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
    });
  }

  async function carregarRecentes() {
    const lista = await api("/passos?limite=8");
    const caixa = $("lista-passos");
    caixa.replaceChildren();
    if (!lista.length) { caixa.innerHTML = '<p class="vazio">Nenhum registro ainda.</p>'; return; }
    lista.forEach(p => caixa.append(criarItem(
      `${fmt(p.quantidade)} passos`,
      brData(p.data_registro) + (p.duracao_min ? ` · ${p.duracao_min} min` : ""),
      [["Editar", () => editar(p)], ["Excluir", () => excluir(p)]])));
  }

  function editar(p) {
    editando = p.id_passos;
    $("p-qtd").value = p.quantidade; $("p-dur").value = p.duracao_min || ""; $("p-data").value = p.data_registro;
    $("p-go").textContent = "Atualizar passos";
    $("titulo-passos").textContent = "Editar registro de passos";
    $("p-cancelar").hidden = false;
    $("p-qtd").focus();
  }

  async function excluir(p) {
    if (!confirm("Excluir este registro de passos?")) return;
    try { await api("/passos/" + p.id_passos, { metodo: "DELETE" }); await recarregar(); }
    catch (err) { dizer("p-msg", err.message); }
  }

  const recarregar = () => Promise.all([carregarResumo(), carregarGrafico(), carregarRecentes()]);

  $("form-passos").onsubmit = async e => {
    e.preventDefault();
    dizer("p-msg", "");
    const quantidade = num("p-qtd"), duracao = num("p-dur"), data = $("p-data").value;
    if (!Number.isInteger(quantidade) || quantidade <= 0) return dizer("p-msg", "Informe um número inteiro de passos maior que 0.");
    if (!data || data > hoje()) return dizer("p-msg", "Escolha uma data de hoje ou anterior.");
    if (duracao !== null && (!Number.isInteger(duracao) || duracao <= 0)) return dizer("p-msg", "A duração deve ser um número inteiro de minutos.");
    const corpo = { quantidade, data, duracao_min: duracao };
    try {
      if (editando) await api("/passos/" + editando, { metodo: "PUT", corpo });
      else await api("/passos", { metodo: "POST", corpo });
      limpar();
      dizer("p-msg", "Passos salvos.", true);
      await recarregar();
    } catch (err) { dizer("p-msg", err.message); }
  };
  $("p-cancelar").onclick = () => { limpar(); dizer("p-msg", ""); };

  $("abas").onclick = e => {
    if (!e.target.dataset.p) return;
    periodo = e.target.dataset.p;
    document.querySelectorAll("#abas button").forEach(b => b.classList.toggle("on", b === e.target));
    carregarGrafico().catch(err => dizer("p-msg", err.message));
  };

  recarregar().catch(err => dizer("p-msg", err.message));
})();
