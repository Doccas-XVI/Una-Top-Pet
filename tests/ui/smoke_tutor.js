/*
 * Teste de interface do aplicativo do tutor, em navegador simulado (jsdom).
 * Passa pelo app inteiro: login, pets, agendamento e a triagem com IA.
 *
 * Como rodar (precisa do Node.js):
 *   1) cd tests/ui && npm install
 *   2) em OUTRO terminal, na raiz do projeto, suba o sistema com um banco de TESTE:
 *        (Windows PowerShell)  Copy-Item Database/clinica_veterinaria.db teste.db; $env:UNATOPPET_DB="teste.db"; $env:UNATOPPET_SEM_ENV="1"; python app.py
 *        (Linux/Mac)           cp Database/clinica_veterinaria.db teste.db; UNATOPPET_SEM_ENV=1 UNATOPPET_DB=teste.db python app.py
 *   3) npm test            (usa http://127.0.0.1:5000; mude com a variável BASE_URL)
 * Não use o banco real: o teste cria tutores, pets e agendamentos.
 * UNATOPPET_SEM_ENV=1 faz o sistema ignorar o .env (o teste espera o modo SIMULAÇÃO e não deve gastar a cota da IA).
 * O Tailwind (CDN) não carrega aqui; o aviso "tailwind is not defined" é normal.
 */
const { JSDOM, CookieJar } = require("jsdom");
const BASE = process.env.BASE_URL || "http://127.0.0.1:5000";
const jar = new CookieJar();
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
let ok = 0, fail = 0;
const check = (n, c, extra = "") => { if (c) { ok++; console.log("  ✓", n); } else { fail++; console.log("  ✗ FALHOU:", n, extra); } };
const PNG = Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), Buffer.alloc(40)]).toString("base64");

(async () => {
  const dom = await JSDOM.fromURL(BASE + "/", {
    runScripts: "dangerously", resources: "usable", cookieJar: jar, pretendToBeVisual: true,
    beforeParse(win) {
      win.fetch = async (url, opts = {}) => {
        const abs = new URL(url, BASE).href;
        const r = await fetch(abs, { ...opts, headers: { ...(opts.headers || {}), cookie: jar.getCookieStringSync(abs) } });
        (r.headers.getSetCookie ? r.headers.getSetCookie() : []).forEach((c) => jar.setCookieSync(c, abs));
        return r;
      };
      win.confirm = () => true;
      win.HTMLElement.prototype.scrollIntoView = () => {};
    },
  });
  const w = dom.window, d = w.document;
  const $ = (id) => d.getElementById(id);
  const estado = () => w.eval("estado");
  const webResponse = await fetch(BASE + "/web");
  const webHtml = await webResponse.text();
  check("portal web responsivo disponível com triagem conectada", webResponse.ok &&
    webHtml.includes("<title>UNA Top Pet • Portal Web do Tutor</title>") &&
    webHtml.includes('id="form-triagem"'));
  await wait(1500);
  check("sem sessão: tela de login visível", !$("screen-auth").classList.contains("hidden"));

  console.log("== Login, pets e agenda");
  await w.handleLogin({ preventDefault() {} }); await wait(800);
  check("login entra no app", !$("app-shell").classList.contains("hidden"));
  check("saudação com nome do banco", $("tutor-greeting").textContent.includes("Ana"));
  check("pet do banco na home (Thor)", $("home-pets-list").textContent.includes("Thor"));
  w.switchTab("pets");
  check("prontuário do banco", $("pet-history-content").textContent.length > 20);
  w.openPetModal(); $("pet-nome").value = "Pipoca"; $("pet-especie").value = "Felina"; $("pet-raca").value = "SRD"; $("pet-nasc").value = "2024-03-01";
  await w.handleSavePet({ preventDefault() {} }); await wait(600);
  check("pet novo aparece (gravado no banco)", $("home-pets-list").textContent.includes("Pipoca"));
  w.openBookingModal();
  check("profissionais filtrados por serviço", !/Nenhum/.test($("book-prof").options[0].textContent));
  w.closeBookingModal();

  console.log("== Triagem com IA");
  w.switchTab("ai");
  const opcoes = [...$("tri-pet").options].map((o) => o.textContent);
  check("seleção de pet lista os pets do tutor", opcoes.some((o) => o.includes("Thor")) && opcoes.some((o) => o.includes("Pipoca")), opcoes.join("|"));
  check("sem chave: banner de SIMULAÇÃO", $("ai-modo-aviso").textContent.includes("SIMULAÇÃO"));
  check("contador de triagens do dia", /5 de 5 triagens restantes/.test($("tri-restantes").textContent), $("tri-restantes").textContent);
  const marcar = (c, b, a, v) => { for (const [n, val] of [["come", c], ["bebe", b], ["ativo", a], ["vomito_diarreia", v]]) d.querySelector(`input[name="q-${n}"][value="${val}"]`).checked = true; };
  const preencher = (texto, respostas = ["sim", "sim", "sim", "nao"]) => { $("tri-pet").value = String(estado().pets.find((p) => p.nome === "Thor").id); $("tri-sintomas").value = texto; marcar(...respostas); };

  preencher("Está coçando muito a orelha desde ontem");
  await w.enviarTriagem({ preventDefault() {} }); await wait(800);
  let card = $("ai-result-card");
  check("resultado de rotina aparece com o aviso fixo", !card.classList.contains("hidden") && card.textContent.includes("consulta de rotina") && card.textContent.includes("não substitui"), card.textContent.slice(0, 120));
  check("resultado marcado como SIMULAÇÃO", card.textContent.includes("SIMULAÇÃO"));
  check("rotina oferece 'Agendar consulta'", card.textContent.includes("Agendar consulta"));
  check("formulário limpo após enviar", $("tri-sintomas").value === "" && !d.querySelector('input[name="q-come"]:checked'));
  check("histórico mostra a triagem", $("ai-historico").textContent.includes("Thor") && $("ai-historico").textContent.includes("simulação"));
  check("contador diminui", /4 de 5 triagens restantes/.test($("tri-restantes").textContent), $("tri-restantes").textContent);
  w.agendarDaTriagem(estado().pets.find((p) => p.nome === "Thor").id);
  check("'Agendar consulta' abre o agendamento com o pet escolhido", !$("modal-booking").classList.contains("hidden") && $("book-pet").selectedOptions[0].textContent.includes("Thor"));
  w.closeBookingModal();

  preencher("Ele teve uma convulsão agora e não responde");
  await w.enviarTriagem({ preventDefault() {} }); await wait(800);
  card = $("ai-result-card");
  check("emergência: alerta vermelho e orientação de ir agora", card.textContent.includes("Emergência") && card.innerHTML.includes("bg-red-50") && card.textContent.includes("Não espere"));
  check("emergência NÃO oferece botão de agendar", !card.textContent.includes("Agendar consulta"));
  check("emergência explica que vem das regras de segurança", card.textContent.includes("regras de segurança"));

  preencher("Está mancando de uma pata");
  w.eval(`fotoTriagem = { mime: "image/png", dados: "${PNG}", preview: "data:image/png;base64,${PNG}" }`);
  await w.enviarTriagem({ preventDefault() {} }); await wait(800);
  check("triagem com foto é aceita e a foto é limpa do formulário", !$("ai-result-card").classList.contains("hidden") && w.eval("fotoTriagem") === null && $("tri-foto-preview").classList.contains("hidden"));

  preencher("<img src=x onerror=alert(1)> vomitou 3 vezes");
  await w.enviarTriagem({ preventDefault() {} }); await wait(800);
  check("texto do tutor é escapado no histórico (sem XSS)", !$("ai-historico").innerHTML.includes("<img src=x") && $("ai-historico").innerHTML.includes("&lt;img"));

  $("tri-pet").value = String(estado().pets[0].id); $("tri-sintomas").value = "Está quieto e estranho hoje";
  await w.enviarTriagem({ preventDefault() {} }); await wait(600);
  check("sem responder as perguntas rápidas: aviso do servidor", $("toast-msg").textContent.includes("perguntas rápidas"), $("toast-msg").textContent);
  check("botão volta a ficar ativo após erro", $("btn-triagem").disabled === false && $("ai-loading").classList.contains("hidden"));

  preencher("Está coçando a outra orelha também");
  await w.enviarTriagem({ preventDefault() {} }); await wait(600);        // 5ª triagem do dia
  preencher("Está coçando o focinho");
  await w.enviarTriagem({ preventDefault() {} }); await wait(600);        // 6ª: bloqueada
  check("6ª triagem do dia é bloqueada com mensagem clara", $("toast-msg").textContent.includes("5 triagens hoje"), $("toast-msg").textContent);

  console.log("== Sair");
  await w.logout(); await wait(300);
  check("logout volta ao login", !$("screen-auth").classList.contains("hidden"));
  console.log(`\n${ok} ok, ${fail} falhas`);
  process.exit(fail ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });
