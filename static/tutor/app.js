// ============================================================================
// UNA Top Pet - aplicativo do tutor (mobile e web responsiva via /api)
// Compartilhado por static/tutor/index.html e static/web/index.html.
// ============================================================================

const $ = (id) => document.getElementById(id);

// Escapa texto antes de colocar em innerHTML (nomes e descrições vêm do banco)
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => (
  { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]
));

// Helper para ícones SVG do sprite da identidade visual
const ico = (name, cls = "") =>
  `<svg class="ico ${cls}" aria-hidden="true"><use href="/static/brand/icons.svg#${name}"/></svg>`;

let estado = { cliente: null, pets: [], servicos: [], profissionais: [], agendamentos: [], historico: [], notificacoes: [], triagens: [], triagem_config: null };
let selectedPetId = null;
let editingPetId = null;

const TAB_META = {
  home: { title: "Início", subtitle: "Resumo dos seus pets, avisos e próximos agendamentos" },
  pets: { title: "Meus pets", subtitle: "Perfil, dados gerais e prontuário de saúde" },
  agenda: { title: "Agenda", subtitle: "Acompanhe e solicite serviços no pet shop" },
  ai: { title: "IA Vet • Triagem", subtitle: "Orientação preliminar a partir dos sintomas" },
};

// ---------------------------------------------------------------- utilidades
async function api(metodo, url, corpo) {
  const opcoes = { method: metodo, headers: { "X-Requested-With": "fetch" }, credentials: "same-origin" };
  if (corpo !== undefined) {
    opcoes.headers["Content-Type"] = "application/json";
    opcoes.body = JSON.stringify(corpo);
  }
  let resp;
  try {
    resp = await fetch(url, opcoes);
  } catch (e) {
    throw new Error("Sem conexão com o servidor.");
  }
  const dados = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    const erro = new Error(dados.erro || "Erro inesperado. Tente novamente.");
    erro.status = resp.status;
    throw erro;
  }
  return dados;
}

function showToast(msg, icon = "✅") {
  const toast = $("toast");
  if (!toast) return;
  $("toast-msg").textContent = msg;
  $("toast-icon").textContent = icon;
  toast.classList.remove("hidden");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => toast.classList.add("hidden"), Math.max(2800, msg.length * 55));
}
const showError = (e) => showToast(e.message || String(e), "⚠️");

const brl = (n) => (n == null ? "—" : Number(n).toLocaleString("pt-BR", { style: "currency", currency: "BRL" }));

function parseDataHora(txt) { return new Date(String(txt).replace(" ", "T")); }
function fmtDataHora(txt) {
  const [d, h] = String(txt).split(" ");
  const [y, m, dia] = d.split("-");
  return `${dia}/${m}/${y} • ${(h || "").slice(0, 5)}`;
}
function fmtData(txt) {
  const [y, m, d] = String(txt).slice(0, 10).split("-");
  return `${d}/${m}/${y}`;
}

function avatarDe(especie) {
  const e = String(especie || "").toLowerCase();
  if (/(can|cão|cao|cachorro|dog)/.test(e)) return "🐶";
  if (/(fel|gato|cat)/.test(e)) return "🐱";
  if (/(ave|pássaro|passaro)/.test(e)) return "🦜";
  return "🐾";
}

function idadeTexto(nasc) {
  if (!nasc) return "Idade não informada";
  const n = new Date(nasc + "T00:00:00");
  const h = new Date();
  let meses = (h.getFullYear() - n.getFullYear()) * 12 + h.getMonth() - n.getMonth();
  if (h.getDate() < n.getDate()) meses--;
  if (meses < 0) meses = 0;
  if (meses < 12) return meses === 1 ? "1 mês" : `${meses} meses`;
  const anos = Math.floor(meses / 12);
  return anos === 1 ? "1 ano" : `${anos} anos`;
}

const especieLabel = (e) => ({ Canina: "Cão", Felina: "Gato" }[e] || e);

function iniciais(nome) {
  const partes = String(nome || "").trim().split(/\s+/).filter(Boolean);
  if (!partes.length) return "U";
  return (partes[0][0] + (partes.length > 1 ? partes[partes.length - 1][0] : "")).toUpperCase();
}

// ---------------------------------------------------------------- carga dos dados
async function carregar() {
  estado = await api("GET", "/api/dados");
  if (!estado.pets.some((p) => p.id === selectedPetId)) selectedPetId = estado.pets.length ? estado.pets[0].id : null;
  renderAll();
}

function mostrarApp() {
  $("screen-auth").classList.add("hidden");
  $("app-shell").classList.remove("hidden");
  const primeiroNome = estado.cliente.nome.split(" ")[0];
  if ($("tutor-greeting")) $("tutor-greeting").textContent = `Olá, ${primeiroNome}! 👋`;
  if ($("tutor-full-name")) $("tutor-full-name").textContent = estado.cliente.nome;
  if ($("tutor-email")) $("tutor-email").textContent = estado.cliente.email || "";
  if ($("tutor-initials")) $("tutor-initials").textContent = iniciais(estado.cliente.nome);
  switchTab("home");
}

// ---------------------------------------------------------------- autenticação
function toggleAuthMode(mode) {
  const isLogin = mode === "login";
  $("form-login").classList.toggle("hidden", !isLogin);
  $("form-register").classList.toggle("hidden", isLogin);
  $("tab-login").classList.toggle("is-active", isLogin);
  $("tab-register").classList.toggle("is-active", !isLogin);
}

async function handleLogin(e) {
  e.preventDefault();
  try {
    await api("POST", "/api/login", { email: $("login-email").value, senha: $("login-senha").value });
    await carregar();
    mostrarApp();
  } catch (err) { showError(err); }
}

async function handleRegister(e) {
  e.preventDefault();
  try {
    await api("POST", "/api/cadastro", {
      Nome: $("reg-nome").value, CPF: $("reg-cpf").value, Telefone: $("reg-tel").value,
      Endereco: $("reg-end").value, Email: $("reg-email").value, senha: $("reg-senha").value,
    });
    await carregar();
    mostrarApp();
    showToast("Tutor cadastrado com sucesso!");
  } catch (err) { showError(err); }
}

async function logout() {
  try { await api("POST", "/api/logout"); } catch (e) { /* sai mesmo assim */ }
  estado = { cliente: null, pets: [], servicos: [], profissionais: [], agendamentos: [], historico: [], notificacoes: [], triagens: [], triagem_config: null };
  selectedPetId = null;
  $("app-shell").classList.add("hidden");
  $("screen-auth").classList.remove("hidden");
}

// Se a sessão ainda estiver ativa, entra direto
async function iniciar() {
  try {
    await carregar();
    mostrarApp();
  } catch (err) {
    if (err.status !== 401) showError(err);
  }
}

// ---------------------------------------------------------------- navegação
function switchTab(tab) {
  ["home", "pets", "agenda", "ai"].forEach((t) => {
    const sec = $(`tab-${t}`);
    if (sec) sec.classList.toggle("hidden", t !== tab);
  });
  document.querySelectorAll("[data-nav]").forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.nav === tab);
  });
  if (TAB_META[tab]) {
    if ($("web-page-title")) $("web-page-title").textContent = TAB_META[tab].title;
    if ($("web-page-subtitle")) $("web-page-subtitle").textContent = TAB_META[tab].subtitle;
  }
  const main = $("main-content");
  if (main) main.scrollTop = 0;
}

function togglePetSubtab(sub) {
  const hist = sub === "history";
  $("pet-history-content").classList.toggle("hidden", !hist);
  $("pet-info-content").classList.toggle("hidden", hist);
  $("subtab-history").classList.toggle("is-active", hist);
  $("subtab-info").classList.toggle("is-active", !hist);
}

// ---------------------------------------------------------------- renderização
function renderAll() {
  renderHome();
  renderPetsTab();
  renderAgenda();
  renderTriagem();
}

function renderHome() {
  // Contadores opcionais (usados no cabeçalho/resumo da versão web)
  const abertos = estado.agendamentos.filter((a) => a.status === "Agendado").length;
  const realizados = estado.agendamentos.filter((a) => a.status === "Realizado").length;
  if ($("stat-pets")) $("stat-pets").textContent = estado.pets.length;
  if ($("stat-agendados")) $("stat-agendados").textContent = abertos;
  if ($("stat-realizados")) $("stat-realizados").textContent = realizados;
  if ($("stat-notificacoes")) $("stat-notificacoes").textContent = estado.notificacoes.length;

  // Avisos do pet shop (ex.: animal pronto para buscar)
  $("notificacoes-box").innerHTML = estado.notificacoes.map((n) => `
    <div class="notice animate-fade-in">
      <span class="tile-icon tile-dark w-9 h-9 rounded-xl">${ico("bell", "w-4 h-4")}</span>
      <div class="flex-1 min-w-0">
        <p class="text-xs font-bold text-primary-900">Aviso do pet shop</p>
        <p class="text-xs text-primary-700 mt-0.5 leading-relaxed">${esc(n.mensagem)}</p>
        <p class="text-[10px] text-primary-400 mt-1 flex items-center gap-1">${ico("clock", "w-3 h-3")} ${esc(fmtDataHora(n.data))}</p>
      </div>
      <button onclick="marcarLida(${n.id})" class="btn btn-lime-soft btn-xs shrink-0">Entendi</button>
    </div>`).join("");

  // Próximo agendamento (status Agendado, a partir de agora)
  const agora = new Date();
  const proximo = estado.agendamentos
    .filter((a) => a.status === "Agendado" && parseDataHora(a.data_hora) >= agora)
    .sort((a, b) => a.data_hora.localeCompare(b.data_hora))[0];
  const card = $("next-appointment-card");
  if (proximo) {
    card.innerHTML = `
      <div class="flex items-center justify-between gap-2 mb-3">
        <span class="text-[10px] uppercase tracking-[.16em] font-semibold bg-white/10 border border-white/15 px-2.5 py-1 rounded-full text-primary-100">Próximo agendamento</span>
        <span class="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-accent text-primary-900">${esc(proximo.status)}</span>
      </div>
      <h4 class="text-base sm:text-lg font-bold text-white leading-snug">${esc(proximo.servico_nome)} • ${esc(proximo.pet_nome)} ${avatarDe(proximo.pet_especie)}</h4>
      <p class="text-xs text-primary-200 mt-1">${esc(proximo.prof_nome)}${proximo.prof_especialidade ? ` (${esc(proximo.prof_especialidade)})` : ""}</p>
      <div class="mt-4 pt-3 border-t border-white/15 flex items-center justify-between gap-2 text-xs font-medium">
        <span class="inline-flex items-center gap-1.5 text-accent-200">${ico("calendar", "w-4 h-4 text-accent")} ${esc(fmtDataHora(proximo.data_hora))}</span>
        <button onclick="switchTab('agenda')" class="inline-flex items-center gap-1 text-white hover:text-accent transition font-semibold">
          Ver todos ${ico("chevron-right", "w-3.5 h-3.5")}
        </button>
      </div>`;
  } else {
    card.innerHTML = `
      <span class="text-[10px] uppercase tracking-[.16em] font-semibold text-accent-300">Próximo agendamento</span>
      <h4 class="text-base sm:text-lg font-bold mt-1 text-white">Nenhum agendamento marcado</h4>
      <p class="text-xs text-primary-200 mt-1">Escolha um serviço e reserve o melhor horário para o seu pet.</p>
      <button onclick="switchTab('agenda'); openBookingModal();" class="btn btn-accent btn-sm mt-4">
        ${ico("calendar-plus")} Agendar agora
      </button>`;
  }

  // Lista de pets (scroll horizontal no mobile, grid na versão web)
  $("home-pets-list").innerHTML = estado.pets.length ? estado.pets.map((p) => `
    <button onclick="selectedPetId=${p.id}; switchTab('pets'); renderPetsTab();" class="pet-tile card card-hover p-3.5 flex flex-col items-center gap-2 text-center">
      <div class="pet-avatar w-12 h-12 text-2xl">${avatarDe(p.especie)}</div>
      <div class="w-full min-w-0">
        <span class="block text-xs font-bold text-primary-900 truncate">${esc(p.nome)}</span>
        <span class="block text-[10px] text-primary-400 truncate">${esc(especieLabel(p.especie))}</span>
        <span class="pet-tile-extra block text-[11px] text-primary-500 mt-1 truncate">${esc(p.raca)} • ${esc(idadeTexto(p.data_nascimento))}</span>
      </div>
    </button>`).join("")
    : `<div class="card p-5 text-center w-full col-span-full">
        <p class="text-xs text-primary-400">Nenhum pet cadastrado ainda. Toque em “+ Novo pet” para começar.</p>
       </div>`;
}

function renderPetsTab() {
  const selector = $("pets-selector");
  selector.innerHTML = estado.pets.map((p) => `
    <button onclick="selectedPetId=${p.id}; renderPetsTab();" class="pill ${p.id === selectedPetId ? "is-active" : ""}">
      <span>${avatarDe(p.especie)}</span>
      <span>${esc(p.nome)}</span>
    </button>`).join("");

  const pet = estado.pets.find((p) => p.id === selectedPetId);
  if (!pet) {
    $("pet-profile-card").innerHTML = `
      <div class="text-center py-6 space-y-3">
        <div class="pet-avatar w-14 h-14 text-2xl mx-auto">🐾</div>
        <p class="text-xs text-primary-400">Nenhum pet cadastrado ainda.</p>
        <button onclick="openPetModal()" class="btn btn-primary btn-sm">${ico("plus")} Cadastrar primeiro pet</button>
      </div>`;
    $("pet-history-content").innerHTML = "";
    $("pet-info-content").innerHTML = "";
    return;
  }

  $("pet-profile-card").innerHTML = `
    <div class="flex items-center gap-3.5">
      <div class="pet-avatar w-14 h-14 text-3xl">${avatarDe(pet.especie)}</div>
      <div class="flex-1 min-w-0">
        <h3 class="text-base font-bold text-primary-900 truncate">${esc(pet.nome)}</h3>
        <p class="text-xs text-primary-500 truncate">${esc(especieLabel(pet.especie))} • ${esc(pet.raca)}</p>
        <div class="flex flex-wrap gap-1.5 mt-2">
          ${pet.porte ? `<span class="chip">Porte: ${esc(pet.porte)}</span>` : ""}
          <span class="chip chip-lime">${esc(idadeTexto(pet.data_nascimento))}</span>
        </div>
      </div>
    </div>
    <div class="flex gap-2 mt-4 pt-3 border-t border-primary-100">
      <button onclick="openPetModal(${pet.id})" class="btn btn-soft btn-sm flex-1">${ico("edit")} Editar</button>
      <button onclick="removePet(${pet.id})" class="btn btn-danger btn-sm flex-1">${ico("trash")} Remover</button>
    </div>`;

  const hist = estado.historico.filter((h) => h.pet_id === pet.id);
  $("pet-history-content").innerHTML = hist.length ? hist.map((h) => `
    <div class="card p-4 space-y-2">
      <div class="flex items-center justify-between gap-2">
        <span class="chip chip-lime">${esc(h.tipo || "Registro")}</span>
        <span class="text-[11px] text-primary-400 inline-flex items-center gap-1">${ico("calendar", "w-3.5 h-3.5")} ${esc(fmtData(h.data))}</span>
      </div>
      <p class="text-xs font-bold text-primary-900">${esc(h.profissional)}</p>
      <p class="text-xs text-primary-600 leading-relaxed">${esc(h.descricao)}</p>
      ${h.anexos.length ? `<div class="pt-1 flex flex-wrap gap-1.5">${h.anexos.map((a) => `<span class="chip break-all">${ico("clip", "w-3 h-3")} ${esc(a)}</span>`).join("")}</div>` : ""}
    </div>`).join("")
    : `<div class="card p-6 text-center"><p class="text-xs text-primary-400">Nenhum registro médico encontrado para ${esc(pet.nome)}.</p></div>`;

  const linha = (rot, val, ultimo) =>
    `<div class="flex justify-between gap-4 py-2.5 ${ultimo ? "" : "border-b border-primary-100"}"><span class="text-primary-400">${rot}</span><span class="font-semibold text-primary-900 text-right">${esc(val)}</span></div>`;
  $("pet-info-content").innerHTML =
    linha("Nome", pet.nome) + linha("Espécie", especieLabel(pet.especie)) + linha("Raça", pet.raca) +
    linha("Sexo", pet.sexo === "M" ? "Macho" : pet.sexo === "F" ? "Fêmea" : "—") +
    linha("Porte", pet.porte || "—") +
    linha("Nascimento", pet.data_nascimento ? fmtData(pet.data_nascimento) : "—", true);
}

function renderAgenda() {
  const ordem = { Agendado: 0, Realizado: 1, Cancelado: 2 };
  const lista = [...estado.agendamentos].sort((a, b) =>
    ordem[a.status] - ordem[b.status] ||
    (a.status === "Agendado" ? a.data_hora.localeCompare(b.data_hora) : b.data_hora.localeCompare(a.data_hora)));

  $("agenda-list").innerHTML = lista.length ? lista.map((a) => {
    const badgeCls = a.status === "Agendado" ? "badge-agendado"
      : a.status === "Realizado" ? "badge-realizado" : "badge-cancelado";
    return `
      <div class="card p-4 flex flex-col justify-between gap-3 ${a.status === "Cancelado" ? "opacity-60" : ""}">
        <div class="space-y-2">
          <div class="flex items-start justify-between gap-2">
            <span class="text-sm font-bold text-primary-900 leading-snug">${esc(a.servico_nome)}</span>
            <span class="badge ${badgeCls}">${esc(a.status)}</span>
          </div>
          <p class="text-xs text-primary-600">
            Pet: <strong class="text-primary-900">${esc(a.pet_nome)}</strong> ${avatarDe(a.pet_especie)} • ${esc(a.prof_nome)}
          </p>
        </div>
        <div class="space-y-2.5">
          <div class="flex items-center justify-between text-xs text-primary-400 pt-2.5 border-t border-primary-100">
            <span class="inline-flex items-center gap-1.5">${ico("calendar", "w-3.5 h-3.5 text-accent-600")} ${esc(fmtDataHora(a.data_hora))}</span>
            <span class="font-bold text-primary-900">${esc(brl(a.preco))}</span>
          </div>
          ${a.status === "Agendado" ? `<button onclick="cancelarAgendamento(${a.id})" class="btn btn-danger btn-sm btn-block">${ico("x")} Cancelar agendamento</button>` : ""}
        </div>
      </div>`;
  }).join("") : `
    <div class="card p-8 text-center col-span-full space-y-3">
      <span class="tile-icon tile-mist w-12 h-12 mx-auto">${ico("calendar")}</span>
      <p class="text-xs text-primary-400">Você ainda não tem agendamentos.</p>
      <button onclick="openBookingModal()" class="btn btn-accent btn-sm">${ico("calendar-plus")} Agendar serviço</button>
    </div>`;
}

// ---------------------------------------------------------------- pets (cadastrar / editar / remover)
function openPetModal(id) {
  editingPetId = id || null;
  const form = $("modal-pet").querySelector("form");
  form.reset();
  $("pet-modal-title").textContent = editingPetId ? "Editar pet" : "Cadastrar novo pet";
  if (editingPetId) {
    const p = estado.pets.find((x) => x.id === editingPetId);
    $("pet-nome").value = p.nome;
    // garante que a espécie atual exista no <select>, mesmo que seja uma não listada
    const sel = $("pet-especie");
    if (![...sel.options].some((o) => o.value === p.especie)) sel.add(new Option(p.especie, p.especie));
    sel.value = p.especie;
    $("pet-raca").value = p.raca;
    if (p.porte) $("pet-porte").value = p.porte;
    if (p.sexo) $("pet-sexo").value = p.sexo;
    $("pet-nasc").value = p.data_nascimento || "";
  }
  $("modal-pet").classList.remove("hidden");
}
function closePetModal() { $("modal-pet").classList.add("hidden"); }

async function handleSavePet(e) {
  e.preventDefault();
  const corpo = {
    nome: $("pet-nome").value, especie: $("pet-especie").value, raca: $("pet-raca").value,
    porte: $("pet-porte").value, sexo: $("pet-sexo").value, data_nascimento: $("pet-nasc").value,
  };
  try {
    if (editingPetId) {
      await api("PUT", `/api/pets/${editingPetId}`, corpo);
    } else {
      const r = await api("POST", "/api/pets", corpo);
      selectedPetId = r.id;
    }
    closePetModal();
    await carregar();
    showToast(editingPetId ? `${corpo.nome} atualizado!` : `${corpo.nome} cadastrado!`);
  } catch (err) { showError(err); }
}

async function removePet(id) {
  const pet = estado.pets.find((p) => p.id === id);
  if (!confirm(`Remover ${pet.nome}? O histórico de saúde fica guardado no pet shop.`)) return;
  try {
    await api("DELETE", `/api/pets/${id}`);
    await carregar();
    showToast(`${pet.nome} removido.`);
  } catch (err) { showError(err); }
}

// ---------------------------------------------------------------- agendamentos
function openBookingModal() {
  if (!estado.pets.length) {
    showToast("Cadastre um pet antes de agendar.", "ℹ️");
    openPetModal();
    return;
  }
  $("book-pet").innerHTML = estado.pets.map((p) =>
    `<option value="${p.id}" ${p.id === selectedPetId ? "selected" : ""}>${avatarDe(p.especie)} ${esc(p.nome)}</option>`).join("");
  $("book-service").innerHTML = estado.servicos.map((s) =>
    `<option value="${s.id}">${esc(s.nome)} (${s.duracao ? s.duracao + "min - " : ""}${esc(brl(s.preco))})</option>`).join("");
  updateBookingProfs();
  // não permite escolher horário no passado
  const agora = new Date();
  agora.setMinutes(agora.getMinutes() - agora.getTimezoneOffset());
  $("book-datetime").min = agora.toISOString().slice(0, 16);
  $("modal-booking").classList.remove("hidden");
}
function closeBookingModal() { $("modal-booking").classList.add("hidden"); }

// Só lista os profissionais habilitados no serviço escolhido
function updateBookingProfs() {
  const sid = Number($("book-service").value);
  const profs = estado.profissionais.filter((p) => p.servicos.includes(sid));
  $("book-prof").innerHTML = profs.length
    ? profs.map((p) => `<option value="${p.id}">${esc(p.nome)}${p.especialidade ? ` (${esc(p.especialidade)})` : ""}</option>`).join("")
    : `<option value="">Nenhum profissional disponível para este serviço</option>`;
}

async function handleAddBooking(e) {
  e.preventDefault();
  try {
    await api("POST", "/api/agendamentos", {
      pet_id: $("book-pet").value, servico_id: $("book-service").value,
      prof_id: $("book-prof").value, data_hora: $("book-datetime").value,
    });
    closeBookingModal();
    e.target.reset();
    await carregar();
    showToast("Agendamento confirmado!");
  } catch (err) { showError(err); }
}

async function cancelarAgendamento(id) {
  if (!confirm("Cancelar este agendamento?")) return;
  try {
    await api("POST", `/api/agendamentos/${id}/cancelar`);
    await carregar();
    showToast("Agendamento cancelado.");
  } catch (err) { showError(err); }
}

async function marcarLida(id) {
  try {
    await api("POST", `/api/notificacoes/${id}/lida`);
    await carregar();
  } catch (err) { showError(err); }
}

// ---------------------------------------------------------------- IA Vet: triagem
const URG_ESTILO = {
  emergencia: { cor: "bg-red-50 border-red-300 text-red-900", icone: "🚨", titulo: "Emergência: procure a clínica agora" },
  prioritaria: { cor: "bg-orange-50 border-orange-300 text-orange-900", icone: "⚠️", titulo: "Atendimento prioritário: procure a clínica hoje" },
  rotina: { cor: "bg-accent-50 border-accent-200 text-primary-900", icone: "✅", titulo: "Sem sinais de alerta graves: consulta de rotina" },
  nao_avaliada: { cor: "bg-primary-50 border-primary-200 text-primary-800", icone: "ℹ️", titulo: "Não foi possível avaliar agora" },
};
const URG_ROTULO = { emergencia: "Emergência", prioritaria: "Prioritário", rotina: "Rotina", nao_avaliada: "Não avaliada" };
const AVISO_PADRAO = "Esta orientação é automática e preliminar. Não é um diagnóstico e não substitui a avaliação de um médico-veterinário. Em caso de dúvida ou se o quadro piorar, procure a clínica.";
let fotoTriagem = null;
let petDaUltimaTriagem = null;

const listaHtml = (titulo, itens) => (itens && itens.length) ? `
  <div><p class="text-[11px] font-bold uppercase tracking-wide opacity-70 mb-0.5">${esc(titulo)}</p>
  <ul class="list-disc ml-4 text-xs space-y-0.5">${itens.map((i) => `<li>${esc(i)}</li>`).join("")}</ul></div>` : "";

function renderTriagem() {
  const cfg = estado.triagem_config || { modo: "simulado", limite_diario: 5, feitas_hoje: 0 };
  const sel = $("tri-pet");
  const atual = sel.value;
  sel.innerHTML = estado.pets.length
    ? estado.pets.map((p) => `<option value="${p.id}">${avatarDe(p.especie)} ${esc(p.nome)}</option>`).join("")
    : `<option value="">Cadastre um pet primeiro</option>`;
  const alvo = estado.pets.some((p) => String(p.id) === atual) ? atual : (selectedPetId || "");
  if (alvo) sel.value = String(alvo);

  $("ai-modo-aviso").innerHTML = cfg.modo === "simulado"
    ? `<div class="notice notice-warn text-[11px]"><span>🧪</span><p><strong>Modo de demonstração (SIMULAÇÃO).</strong> Nenhuma inteligência artificial real está ligada: o resultado é fictício. Sinais graves ainda são detectados pelas regras de segurança.</p></div>`
    : `<div class="notice text-[11px]"><span>🔒</span><p>Sua descrição e a foto (se enviar) são analisadas por um serviço externo de inteligência artificial. <strong>Não escreva nome, telefone, CPF ou endereço.</strong></p></div>`;
  const restantes = Math.max(0, cfg.limite_diario - cfg.feitas_hoje);
  $("tri-restantes").textContent = `${restantes} de ${cfg.limite_diario} triagens restantes hoje`;
  $("btn-triagem").disabled = !estado.pets.length;

  const hist = estado.triagens || [];
  $("ai-historico").innerHTML = hist.length ? hist.map((t) => {
    const est = URG_ESTILO[t.urgencia] || URG_ESTILO.nao_avaliada;
    const r = t.resultado || {};
    return `
      <details class="card p-3">
        <summary class="cursor-pointer text-xs flex items-center justify-between gap-2">
          <span class="font-semibold text-primary-700">${esc(t.pet_nome)} • ${esc(fmtDataHora(t.data_hora))}</span>
          <span class="badge ${est.cor}">${esc(URG_ROTULO[t.urgencia] || t.urgencia)}${t.simulado ? " (simulação)" : ""}</span>
        </summary>
        <div class="mt-2 space-y-2 text-xs text-primary-600">
          <p><strong>Você relatou:</strong> ${esc(t.sintomas)}</p>
          <p>${esc(r.resumo)}</p>
          ${listaHtml("Sinais de alerta", r.sinais_de_alerta)}${listaHtml("Cuidados seguros", r.cuidados_seguros)}${listaHtml("O que observar", r.o_que_observar)}
          ${t.status === "Revisada" ? `<p class="text-[11px] font-semibold text-primary-700">✔ Revisada pela clínica</p>` : ""}
        </div>
      </details>`;
  }).join("") : `<p class="text-xs text-primary-400">Nenhuma triagem feita ainda.</p>`;
}

function reduzirImagem(file, maxLado = 1024) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      const escala = Math.min(1, maxLado / Math.max(img.width, img.height));
      const c = document.createElement("canvas");
      c.width = Math.max(1, Math.round(img.width * escala));
      c.height = Math.max(1, Math.round(img.height * escala));
      c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
      URL.revokeObjectURL(url);
      const dataUrl = c.toDataURL("image/jpeg", 0.8);
      resolve({ mime: "image/jpeg", dados: dataUrl.split(",")[1], preview: dataUrl });
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("Não foi possível ler esta imagem.")); };
    img.src = url;
  });
}

async function onFotoSelecionada(input) {
  const arquivo = input.files && input.files[0];
  if (!arquivo) return removerFoto();
  if (!arquivo.type.startsWith("image/")) { input.value = ""; return showToast("Escolha um arquivo de imagem.", "⚠️"); }
  try {
    fotoTriagem = await reduzirImagem(arquivo);
    $("tri-foto-img").src = fotoTriagem.preview;
    $("tri-foto-preview").classList.remove("hidden");
  } catch (err) { input.value = ""; fotoTriagem = null; showError(err); }
}

function removerFoto() {
  fotoTriagem = null;
  $("tri-foto").value = "";
  $("tri-foto-preview").classList.add("hidden");
}

async function enviarTriagem(e) {
  e.preventDefault();
  const resposta = (nome) => { const r = document.querySelector(`input[name="q-${nome}"]:checked`); return r ? r.value : null; };
  const corpo = {
    pet_id: $("tri-pet").value, sintomas: $("tri-sintomas").value, duracao: $("tri-duracao").value,
    respostas: { come: resposta("come"), bebe: resposta("bebe"), ativo: resposta("ativo"), vomito_diarreia: resposta("vomito_diarreia") },
  };
  if (fotoTriagem) corpo.foto = { mime: fotoTriagem.mime, dados: fotoTriagem.dados };
  petDaUltimaTriagem = corpo.pet_id;

  $("btn-triagem").disabled = true;
  $("ai-result-card").classList.add("hidden");
  $("ai-loading").classList.remove("hidden");
  try {
    const r = await api("POST", "/api/triagem", corpo);
    renderResultado(r);
    $("tri-sintomas").value = "";
    $("tri-contador").textContent = "0";
    removerFoto();
    document.querySelectorAll('#form-triagem input[type="radio"]').forEach((x) => { x.checked = false; });
    await carregar();
  } catch (err) {
    showError(err);
  } finally {
    $("ai-loading").classList.add("hidden");
    $("btn-triagem").disabled = !estado.pets.length;
  }
}

function renderResultado(r) {
  const est = URG_ESTILO[r.urgencia] || URG_ESTILO.nao_avaliada;
  const notas = [];
  if (r.simulado) notas.push("🧪 SIMULAÇÃO: resultado fictício, sem inteligência artificial real.");
  if (r.origem === "regra" && r.urgencia === "emergencia") notas.push("Este alerta vem das regras de segurança do sistema e não depende da IA.");
  else if (!r.ia_respondeu) notas.push("A análise automática não estava disponível agora; mostramos a orientação padrão para estes sinais.");
  const card = $("ai-result-card");
  card.innerHTML = `
    <div class="card border-2 p-4 space-y-3 ${est.cor}">
      <div class="flex items-start gap-2"><span class="text-2xl">${est.icone}</span>
        <div><p class="text-sm font-bold">${esc(est.titulo)}</p><p class="text-xs mt-1 leading-relaxed">${esc(r.resumo)}</p></div></div>
      ${listaHtml("Sinais de alerta", r.sinais_de_alerta)}${listaHtml("Cuidados seguros", r.cuidados_seguros)}${listaHtml("O que observar", r.o_que_observar)}
      ${notas.map((n) => `<p class="text-[11px] font-semibold opacity-80">${esc(n)}</p>`).join("")}
    </div>
    <div class="notice notice-warn text-[11px]"><span>⚠️</span><p><strong>Aviso:</strong> ${esc(r.aviso || AVISO_PADRAO)}</p></div>
    ${r.urgencia === "emergencia"
      ? `<p class="text-xs font-bold text-red-700 text-center">Não espere para agendar: vá à clínica veterinária agora.</p>`
      : `<button onclick="agendarDaTriagem(${Number(petDaUltimaTriagem) || 0})" class="btn btn-accent btn-block">Agendar consulta com veterinário</button>`}`;
  card.classList.remove("hidden");
  card.scrollIntoView && card.scrollIntoView({ behavior: "smooth", block: "start" });
}

function agendarDaTriagem(petId) {
  if (petId) selectedPetId = petId;
  switchTab("agenda");
  openBookingModal();
}

// Fecha modais ao pressionar Esc ou clicar no fundo escuro
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") { closePetModal(); closeBookingModal(); }
});
["modal-pet", "modal-booking"].forEach((id) => {
  const el = $(id);
  if (el) el.addEventListener("click", (e) => { if (e.target === el) el.classList.add("hidden"); });
});

iniciar();
