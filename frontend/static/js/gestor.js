// Área do gestor: entrar, criar senha e sair. Regras de acesso ficam na API;
// a tela só reage aos erros (code/message). Mesma linguagem visual da tela de registro.
// Todo texto vindo da API entra por textContent (nunca innerHTML).

import { ApiError, authApi, managerApi, NetworkError } from "./api.js";

const $ = (id) => document.getElementById(id);
const main = $("main");
const actions = $("topbar-actions");
const banners = $("banners");

const SVG_NS = "http://www.w3.org/2000/svg";

/** Ícone do conjunto definido em gestor.html (SVG sprite). Decorativo. */
function icon(name) {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  const use = document.createElementNS(SVG_NS, "use");
  use.setAttribute("href", `#${name}`);
  svg.append(use);
  return svg;
}

/** Cria um elemento com atributos e filhos (texto ou nós), sem innerHTML. */
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === undefined || value === null || value === false) continue;
    if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : String(value));
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined));
  return node;
}

function describeError(error) {
  if (error instanceof ApiError) return error.message;
  if (error instanceof NetworkError) {
    return error.kind === "timeout"
      ? "O servidor demorou demais para responder. Tente de novo."
      : "Sem conexão com o servidor. Verifique a rede e tente de novo.";
  }
  return "Não foi possível concluir. Tente de novo.";
}

const KIND_ICON = { error: "i-alert", warn: "i-alert", ok: "i-check", info: "i-info" };

function message(kind, text, action) {
  const box = el("div", { class: `message message-${kind}`, role: kind === "error" ? "alert" : "status" },
    icon(KIND_ICON[kind] ?? "i-info"), el("span", { text }));
  if (action) {
    box.append(el("button", { class: "btn btn-secondary", type: "button", onclick: action.onClick, text: action.label }));
  }
  return box;
}

/** Envia uma ação uma vez só; troca só o rótulo (``.label``), preservando o ícone. */
function busy(button, busyLabel, action) {
  return async () => {
    if (button.disabled) return;
    const target = button.querySelector(".label") ?? button;
    const original = target.textContent;
    button.disabled = true;
    button.setAttribute("aria-busy", "true");
    target.textContent = busyLabel;
    try {
      await action();
    } finally {
      button.disabled = false;
      button.removeAttribute("aria-busy");
      target.textContent = original;
    }
  };
}

/** Campo de senha com botão para mostrar/ocultar. */
function passwordField({ id, label, autocomplete, describedBy }) {
  const input = el("input", {
    id, class: "input", type: "password", autocomplete, required: true, "aria-describedby": describedBy,
  });
  const setShown = (shown) => {
    input.type = shown ? "text" : "password";
    toggle.setAttribute("aria-pressed", String(shown));
    toggle.setAttribute("aria-label", shown ? "Ocultar senha" : "Mostrar senha");
    toggle.title = shown ? "Ocultar senha" : "Mostrar senha";
    toggle.replaceChildren(icon(shown ? "i-eye-off" : "i-eye"));
  };
  const toggle = el("button", {
    class: "btn btn-ghost pw-toggle", type: "button", "aria-pressed": "false",
    "aria-label": "Mostrar senha", title: "Mostrar senha",
    onclick: () => setShown(input.type === "password"),
  }, icon("i-eye"));
  return {
    input,
    node: el("div", { class: "field" }, el("label", { for: id, text: label }), el("div", { class: "pw-wrap" }, input, toggle)),
  };
}

/** Aviso enquanto a tecla Caps Lock está ativa: evita senha digitada em maiúsculas sem querer. */
function capsLockHint(input, id) {
  const hint = el("p", { id, class: "caps", role: "status", hidden: true }, icon("i-alert"), el("span", { text: "Caps Lock está ativado." }));
  const check = (event) => { hint.hidden = !event.getModifierState?.("CapsLock"); };
  input.addEventListener("keydown", check);
  input.addEventListener("keyup", check);
  return hint;
}

function logoutButton() {
  return el("button", { class: "btn btn-secondary", type: "button", onclick: logout },
    icon("i-logout"), el("span", { class: "label", text: "Sair" }));
}

function setActions(...nodes) {
  actions.replaceChildren(...nodes);
}

// ---------------------------------------------------------------- telas

function renderLogin(notice) {
  setActions();
  const errorBox = el("div", { id: "login-error" });
  const email = el("input", {
    id: "login-email", class: "input", type: "email", name: "email", autocomplete: "username",
    required: true, placeholder: "nome@unistein.com.br", spellcheck: "false",
  });
  const password = passwordField({ id: "login-password", label: "Senha", autocomplete: "current-password", describedBy: "login-caps" });
  const caps = capsLockHint(password.input, "login-caps");
  const submit = el("button", { class: "btn btn-primary", type: "submit" },
    icon("i-login"), el("span", { class: "label", text: "Entrar" }));

  const submitAction = busy(submit, "Entrando…", async () => {
    errorBox.replaceChildren();
    if (!email.value.trim() || !password.input.value) {
      errorBox.append(message("error", "Preencha o e-mail e a senha."));
      (email.value.trim() ? password.input : email).focus();
      return;
    }
    try {
      const user = await authApi.login(email.value.trim(), password.input.value);
      routeAfterAuth(user);
    } catch (error) {
      password.input.value = "";
      errorBox.replaceChildren(message("error", describeError(error)));
      password.input.focus();
    }
  });

  main.replaceChildren(
    el("section", { class: "card auth-page", "aria-labelledby": "login-title" },
      el("a", { class: "btn btn-link back", href: "/" }, icon("i-arrow-left"), "Voltar ao registro de manutenção"),
      el("h1", { id: "login-title", tabindex: "-1", text: "Entrar na área do gestor" }),
      el("p", { class: "muted", text: "Use o e-mail e a senha informados pelo administrador principal." }),
      notice ? message("info", notice) : null,
      errorBox,
      el("form", { class: "auth-form", novalidate: true, onsubmit: (event) => { event.preventDefault(); submitAction(); } },
        el("div", { class: "field" }, el("label", { for: "login-email", text: "E-mail" }), email),
        password.node,
        caps,
        submit,
      ),
      el("details", { class: "help" },
        el("summary", {}, icon("i-help"), "Não consegue entrar?"),
        el("ol", {},
          el("li", { text: "Confira se o e-mail está escrito como foi cadastrado." }),
          el("li", { text: "No primeiro acesso, use a senha temporária entregue pelo administrador." }),
          el("li", { text: "Se a senha foi esquecida, peça ao administrador principal para redefini-la na tela Usuários." }),
        ),
      ),
    ),
  );
  email.focus();
}

const RULES = [
  ["8 caracteres ou mais", (v) => v.length >= 8],
  ["pelo menos uma letra e um número", (v) => /[A-Za-z]/.test(v) && /\d/.test(v)],
];

function renderChangePassword(user) {
  const current = passwordField({ id: "cp-current", label: "Senha temporária", autocomplete: "current-password" });
  const next = passwordField({ id: "cp-new", label: "Nova senha", autocomplete: "new-password", describedBy: "cp-rules" });
  const confirm = passwordField({ id: "cp-confirm", label: "Confirmar nova senha", autocomplete: "new-password" });
  const errorBox = el("div", { id: "cp-error" });
  const rules = el("ul", { id: "cp-rules", class: "rules" });
  const paintRules = () => rules.replaceChildren(...RULES.map(([label, test]) => {
    const ok = test(next.input.value);
    return el("li", { "data-ok": String(ok) }, icon(ok ? "i-check-circle" : "i-circle"),
      el("span", { text: label }), el("span", { class: "sr-only", text: ok ? ": atendido" : ": pendente" }));
  }));
  next.input.addEventListener("input", paintRules);
  paintRules();

  const submit = el("button", { class: "btn btn-primary", type: "submit" },
    icon("i-save"), el("span", { class: "label", text: "Salvar e continuar" }));
  const submitAction = busy(submit, "Salvando…", async () => {
    errorBox.replaceChildren();
    if (next.input.value !== confirm.input.value) {
      confirm.input.setAttribute("aria-invalid", "true");
      errorBox.append(message("error", "As senhas não são iguais. Digite de novo."));
      confirm.input.focus();
      return;
    }
    confirm.input.removeAttribute("aria-invalid");
    try {
      await authApi.changePassword(current.input.value, next.input.value);
      setActions();
      routeTo("painel", "Senha criada. Bem-vindo à área do gestor.");
    } catch (error) {
      // A API diz o que falhou (senha atual, força, igual à anterior).
      if (error instanceof ApiError && error.code === "unauthenticated") {
        routeTo("login", "Sua sessão expirou. Entre novamente.");
        return;
      }
      errorBox.replaceChildren(message("error", describeError(error)));
    }
  });

  setActions(logoutButton());
  main.replaceChildren(
    el("section", { class: "card auth-page", "aria-labelledby": "cp-title" },
      el("h1", { id: "cp-title", tabindex: "-1", text: "Crie sua senha" }),
      el("p", { class: "muted", text: `Olá, ${user.name}. Sua conta foi criada com uma senha temporária. Crie uma senha só sua para continuar.` }),
      errorBox,
      el("form", { class: "auth-form", novalidate: true, onsubmit: (event) => { event.preventDefault(); submitAction(); } },
        current.node,
        next.node,
        rules,
        confirm.node,
        submit,
      ),
    ),
  );
  current.input.focus();
}

const SOON = [
  ["i-chart", "Indicadores", false],
  ["i-box", "Máquinas e subconjuntos", false],
  ["i-shield", "Usuários", true],
];

function renderPanel(user, notice) {
  setActions(
    el("span", { class: "tag", text: user.role === "owner" ? "Administrador principal" : "Gestor" }),
    el("span", { class: "muted", text: user.name }),
    logoutButton(),
  );
  const soon = SOON.filter(([, , ownerOnly]) => !ownerOnly || user.role === "owner");
  main.replaceChildren(
    el("section", { class: "card auth-page wide", "aria-labelledby": "panel-title" },
      notice ? message("ok", notice) : null,
      el("h1", { id: "panel-title", tabindex: "-1", text: `Olá, ${user.name}` }),
      el("p", { class: "muted", text: "Este é o início da área do gestor." }),
      el("div", { class: "quick" },
        el("a", { class: "btn btn-primary", href: "/" }, icon("i-tool"), el("span", { class: "label", text: "Registrar manutenção" })),
        el("a", { class: "btn btn-secondary", href: "#tecnicos" }, icon("i-user"), el("span", { class: "label", text: "Técnicos e funções" })),
      ),
      el("h2", { class: "section-title", text: "Próximas etapas" }),
      el("ul", { class: "soon" }, ...soon.map(([name, label]) =>
        el("li", {}, icon(name), el("span", { text: label }), el("span", { class: "tag", text: "Em breve" })))),
    ),
  );
  $("panel-title").focus();
}

const FILTERS = [["all", "Todos"], ["active", "Ativos"], ["inactive", "Inativos"]];

/** Técnicos e funções técnicas numa só tela. A API valida tudo; aqui só se exibe. */
async function renderTechnicians(user, notice) {
  setActions(logoutButton());
  const state = { technicians: [], functions: [], query: "", status: "all", functionId: "all" };
  const feedback = el("div", { id: "tec-feedback", "aria-live": "polite" },
    notice ? message("ok", notice) : null);

  const search = el("input", {
    id: "tec-search", class: "input", type: "search", placeholder: "Buscar por nome",
    "aria-label": "Buscar técnico por nome",
    oninput: () => { state.query = search.value.trim().toLowerCase(); drawTable(); },
  });
  const statusSelect = el("select", {
    id: "tec-status", class: "input", "aria-label": "Mostrar técnicos",
    onchange: () => { state.status = statusSelect.value; drawTable(); },
  }, ...FILTERS.map(([value, label]) => el("option", { value, text: label })));
  const functionFilter = el("select", {
    id: "tec-function", class: "input", "aria-label": "Filtrar técnicos por função",
    onchange: () => { state.functionId = functionFilter.value; drawTable(); },
  }, el("option", { value: "all", text: "Todas as funções" }));
  const tableBody = el("tbody", {});
  const tableEmpty = el("p", { class: "muted", role: "status" });
  const table = el("table", { class: "data-table" },
    el("thead", {}, el("tr", {}, ...["Nome", "Função", "Manutenções", "Situação", "Ações"]
      .map((heading) => el("th", { scope: "col", text: heading })))),
    tableBody);

  const newName = el("input", {
    id: "tec-new-name", class: "input", required: true, maxlength: 100, autocomplete: "off",
    placeholder: "Nome e sobrenome", "aria-describedby": "tec-new-hint",
  });
  const newFunction = el("select", { id: "tec-new-function", class: "input", "aria-label": "Função do novo técnico" });
  const createButton = el("button", { class: "btn btn-primary", type: "submit" },
    icon("i-plus"), el("span", { class: "label", text: "Cadastrar técnico" }));

  const fnName = el("input", {
    id: "fn-new-name", class: "input", required: true, maxlength: 50, autocomplete: "off",
    placeholder: "Nome da função", "aria-label": "Nome da nova função",
  });
  const fnButton = el("button", { class: "btn btn-secondary", type: "submit" },
    icon("i-plus"), el("span", { class: "label", text: "Adicionar função" }));
  const fnList = el("ul", { class: "fn-list", "aria-label": "Funções técnicas" });

  const dialog = el("dialog", { id: "tec-edit", class: "dialog", "aria-labelledby": "tec-edit-title" });

  const activeFunctions = () => state.functions.filter((f) => f.active);

  function fillFunctionSelect(select, selectedId) {
    const options = activeFunctions().map((f) => el("option", { value: String(f.id), text: f.name }));
    select.replaceChildren(...(options.length
      ? options
      : [el("option", { value: "", text: "Nenhuma função ativa" })]));
    if (selectedId !== undefined) select.value = String(selectedId);
    select.disabled = options.length === 0;
  }

  function drawTable() {
    const rows = state.technicians.filter((t) =>
      (state.status === "all" || (state.status === "active") === t.active) &&
      (state.functionId === "all" || String(t.function_id) === state.functionId) &&
      (!state.query || t.name.toLowerCase().includes(state.query)));
    tableBody.replaceChildren(...rows.map((t) => el("tr", { "data-id": t.id },
      el("th", { scope: "row", text: t.name }),
      el("td", { text: t.function_name }),
      el("td", { text: String(t.maintenance_count) }),
      el("td", {}, el("span", { class: `tag ${t.active ? "tag-ok" : "tag-off"}`, text: t.active ? "Ativo" : "Inativo" })),
      el("td", { class: "row-actions" },
        el("button", { class: "btn btn-ghost", type: "button", onclick: () => openEdit(t) },
          icon("i-tool"), el("span", { text: "Editar" })),
        el("button", { class: "btn btn-ghost", type: "button", onclick: () => toggleTechnician(t) },
          icon(t.active ? "i-eye-off" : "i-check"),
          el("span", { text: t.active ? "Desativar" : "Ativar" })),
      ),
    )));
    const empty = state.technicians.length === 0
      ? "Nenhum técnico cadastrado ainda."
      : rows.length === 0 ? "Nenhum técnico encontrado com esses filtros." : "";
    tableEmpty.textContent = empty;
    table.hidden = rows.length === 0;
  }

  function drawFunctions() {
    fnList.replaceChildren(...state.functions.map((f) => el("li", {},
      el("span", { text: f.name }),
      el("span", { class: `tag ${f.active ? "tag-ok" : "tag-off"}`, text: f.active ? "Ativa" : "Inativa" }),
      el("button", { class: "btn btn-ghost", type: "button", onclick: () => toggleFunction(f) },
        icon(f.active ? "i-eye-off" : "i-check"),
        el("span", { text: f.active ? "Desativar" : "Ativar" })),
    )));
  }

  async function reload() {
    [state.technicians, state.functions] = await Promise.all([
      managerApi.listTechnicians(), managerApi.listFunctions(),
    ]);
    const previous = newFunction.value;
    fillFunctionSelect(newFunction, previous || undefined);
    // Filtro lista todas as funções, inclusive as inativas: técnicos podem estar nelas.
    const chosen = functionFilter.value || "all";
    functionFilter.replaceChildren(
      el("option", { value: "all", text: "Todas as funções" }),
      ...state.functions.map((f) => el("option", { value: String(f.id), text: f.active ? f.name : `${f.name} (inativa)` })),
    );
    functionFilter.value = [...functionFilter.options].some((o) => o.value === chosen) ? chosen : "all";
    state.functionId = functionFilter.value;
    drawTable();
    drawFunctions();
  }

  async function run(action, okText) {
    feedback.replaceChildren();
    try {
      await action();
      await reload();
      if (okText) feedback.append(message("ok", okText));
    } catch (error) {
      feedback.append(message("error", describeError(error)));
    }
  }

  function toggleTechnician(t) {
    const okText = t.active
      ? "Técnico desativado. Ele deixa de aparecer nos registros novos."
      : "Técnico ativado de novo.";
    return run(() => managerApi.setTechnicianActive(t.id, !t.active), okText);
  }

  function toggleFunction(f) {
    const okText = f.active
      ? "Função desativada. Ela não pode ser usada em técnicos novos."
      : "Função ativada de novo.";
    return run(() => managerApi.setFunctionActive(f.id, !f.active), okText);
  }

  function openEdit(t) {
    const name = el("input", { id: "tec-edit-name", class: "input", required: true, maxlength: 100, value: t.name });
    const fn = el("select", { id: "tec-edit-function", class: "input", "aria-label": "Função" });
    // Mantém a função atual mesmo se estiver inativa; a API só exige ativa ao trocar.
    const options = state.functions
      .filter((f) => f.active || f.id === t.function_id)
      .map((f) => el("option", { value: String(f.id), text: f.active ? f.name : `${f.name} (inativa)` }));
    fn.replaceChildren(...options);
    fn.value = String(t.function_id);
    const errorBox = el("div", { "aria-live": "polite" });
    const save = el("button", { class: "btn btn-primary", type: "submit" },
      icon("i-save"), el("span", { class: "label", text: "Salvar" }));
    const form = el("form", {
      class: "auth-form",
      onsubmit: async (event) => {
        event.preventDefault();
        errorBox.replaceChildren();
        try {
          await managerApi.updateTechnician(t.id, { name: name.value.trim(), function_id: Number(fn.value) });
          dialog.close();
          await run(() => Promise.resolve(), "Técnico atualizado.");
        } catch (error) {
          errorBox.append(message("error", describeError(error)));
        }
      },
    },
      el("div", { class: "field" }, el("label", { for: "tec-edit-name", text: "Nome" }), name),
      el("div", { class: "field" }, el("label", { for: "tec-edit-function", text: "Função" }), fn),
      errorBox,
      el("div", { class: "dialog-actions" },
        el("button", { class: "btn btn-secondary", type: "button", onclick: () => dialog.close() }, el("span", { text: "Cancelar" })),
        save),
    );
    dialog.replaceChildren(el("h2", { id: "tec-edit-title", text: "Editar técnico" }), form);
    dialog.showModal();
    name.focus();
  }

  const createForm = el("form", {
    class: "inline-form", "aria-label": "Cadastrar técnico",
    onsubmit: (event) => {
      event.preventDefault();
      busy(createButton, "Cadastrando…", () => run(async () => {
        await managerApi.createTechnician({ name: newName.value.trim(), function_id: Number(newFunction.value) });
        newName.value = "";
      }, "Técnico cadastrado."))();
    },
  },
    el("div", { class: "field" }, el("label", { for: "tec-new-name", text: "Nome" }), newName),
    el("div", { class: "field" }, el("label", { for: "tec-new-function", text: "Função" }), newFunction),
    el("p", { id: "tec-new-hint", class: "hint", text: "Nome único: não diferencia maiúsculas nem espaços." }),
    createButton);

  const fnForm = el("form", {
    class: "inline-form", "aria-label": "Adicionar função técnica",
    onsubmit: (event) => {
      event.preventDefault();
      busy(fnButton, "Adicionando…", () => run(async () => {
        await managerApi.createFunction(fnName.value.trim());
        fnName.value = "";
      }, "Função adicionada."))();
    },
  },
    el("div", { class: "field" }, el("label", { for: "fn-new-name", text: "Nova função" }), fnName),
    fnButton);

  main.replaceChildren(
    el("section", { class: "page-head" },
      el("a", { class: "btn btn-link back", href: "#painel" }, icon("i-arrow-left"), "Voltar ao início"),
      el("h1", { id: "tec-title", tabindex: "-1", text: "Técnicos e funções" }),
    ),
    feedback,
    el("div", { class: "grid-2" },
      el("section", { class: "card", "aria-labelledby": "tec-list-title" },
        el("h2", { id: "tec-list-title", class: "section-title", text: "Técnicos" }),
        el("div", { class: "toolbar" }, search, functionFilter, statusSelect),
        table,
        tableEmpty,
        el("h3", { class: "section-title small", text: "Novo técnico" }),
        createForm,
      ),
      el("section", { class: "card", "aria-labelledby": "fn-title" },
        el("h2", { id: "fn-title", class: "section-title", text: "Funções técnicas" }),
        el("p", { class: "muted", text: "Funções não são excluídas. Desativar apenas tira a função das escolhas." }),
        fnList,
        fnForm,
      ),
    ),
    dialog,
  );

  try {
    await reload();
  } catch (error) {
    feedback.append(message("error", describeError(error)));
  }
  $("tec-title").focus();
}

function renderLoadError(error) {
  setActions();
  main.replaceChildren(
    el("section", { class: "card auth-page", "aria-labelledby": "load-error-title" },
      el("h1", { id: "load-error-title", tabindex: "-1", text: "Não foi possível abrir a área do gestor" }),
      message("error", describeError(error)),
      el("button", { class: "btn btn-primary", type: "button", onclick: () => render(currentRoute()) },
        icon("i-clock"), el("span", { class: "label", text: "Tentar de novo" })),
    ),
  );
}

// ---------------------------------------------------------------- rotas

/** Decide a tela a partir do usuário devolvido pela API. */
function routeAfterAuth(user) {
  if (user.must_change_password) return routeTo("trocar-senha");
  return routeTo("painel");
}

async function logout() {
  try {
    await authApi.logout();
  } catch {
    // Mesmo sem resposta, a sessão deixa de ser usada pela tela.
  }
  routeTo("login", "Você saiu da área do gestor.");
}

let pendingNotice = null;
let currentUser = null;

function routeTo(name, notice) {
  const next = `#${name}`;
  if (location.hash === next) return render(name, notice);
  location.hash = next;
  // hashchange chama render; o aviso segue por esta variável.
  pendingNotice = notice ?? null;
  return undefined;
}

async function render(name, notice = pendingNotice) {
  pendingNotice = null;
  banners.replaceChildren();
  if (name === "login") return renderLogin(notice);

  main.replaceChildren(el("p", { class: "muted", role: "status", text: "Carregando…" }));
  try {
    currentUser = currentUser ?? (await authApi.me());
  } catch (error) {
    currentUser = null;
    if (error instanceof ApiError && error.code === "unauthenticated") {
      return routeTo("login", "Entre com sua conta de gestor para acessar essa área.");
    }
    return renderLoadError(error);
  }

  if (currentUser.must_change_password && name !== "trocar-senha") return routeTo("trocar-senha");
  if (!currentUser.must_change_password && name === "trocar-senha") return routeTo("painel");
  if (name === "trocar-senha") return renderChangePassword(currentUser);
  if (name === "tecnicos") return renderTechnicians(currentUser, notice);
  return renderPanel(currentUser, notice);
}

function currentRoute() {
  const name = location.hash.slice(1);
  return ["login", "trocar-senha", "painel", "tecnicos"].includes(name) ? name : "painel";
}

window.addEventListener("hashchange", () => {
  currentUser = null; // a cada troca de tela, relê a sessão na API
  render(currentRoute());
});

// ------------------------------------------------------------ modo escuro

function setupTheme() {
  const root = document.documentElement;
  const toggle = $("theme-toggle");
  const prefersDark = window.matchMedia("(prefers-color-scheme: dark)");
  let stored = null;
  try { stored = localStorage.getItem("theme"); } catch { /* sem armazenamento */ }
  if (stored === "dark" || stored === "light") root.dataset.theme = stored;

  const isDark = () => (root.dataset.theme ?? (prefersDark.matches ? "dark" : "light")) === "dark";
  const paint = () => {
    toggle.setAttribute("aria-pressed", String(isDark()));
    $("theme-label").textContent = isDark() ? "Modo claro" : "Modo escuro";
  };
  toggle.addEventListener("click", () => {
    root.dataset.theme = isDark() ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch { /* idem */ }
    paint();
  });
  prefersDark.addEventListener("change", paint);
  paint();
}

setupTheme();
// Ao entrar: se houver sessão válida, vai direto ao painel; senão, pede login.
render(location.hash ? currentRoute() : "painel");
