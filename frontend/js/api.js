// Conversa com a API (FastAPI) e guarda a sessão de login.
const TOKEN_KEY = "passo_token";
const getToken = () => localStorage.getItem(TOKEN_KEY);
const setToken = t => localStorage.setItem(TOKEN_KEY, t);

function sair() {
  localStorage.removeItem(TOKEN_KEY);
  location.href = "index.html";
}

// Faz uma chamada à API e devolve o JSON. Em caso de erro, lança uma Error com
// a mensagem em português que a API devolveu (RN17).
async function api(caminho, { metodo = "GET", corpo = null, auth = true } = {}) {
  const cabecalhos = { "Content-Type": "application/json" };
  if (auth) cabecalhos.Authorization = "Bearer " + getToken();
  let resp;
  try {
    resp = await fetch(API_URL + caminho, { method: metodo, headers: cabecalhos, body: corpo ? JSON.stringify(corpo) : null });
  } catch (e) {
    throw new Error("Não foi possível falar com o servidor. Confira se a API está ligada.");
  }
  if (resp.status === 401 && auth) {
    sair();
    throw new Error("Sessão expirada. Entre novamente.");
  }
  let dados = null;
  try { dados = await resp.json(); } catch (e) { /* resposta sem corpo */ }
  if (!resp.ok) throw new Error((dados && typeof dados.detail === "string" && dados.detail) || "Algo deu errado. Tente novamente.");
  return dados;
}
