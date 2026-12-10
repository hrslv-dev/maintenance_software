// Área do gestor: entrar, criar senha e sair. Regras de acesso ficam na API;
// a tela só reage aos erros (code/message). Mesma linguagem visual da tela de registro.
// Todo texto vindo da API entra por textContent (nunca innerHTML).

import { ApiError, authApi, NetworkError } from "./api.js";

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
  ["i-user", "Técnicos", false],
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
      ),
      el("h2", { class: "section-title", text: "Próximas etapas" }),
      el("ul", { class: "soon" }, ...soon.map(([name, label]) =>
        el("li", {}, icon(name), el("span", { text: label }), el("span", { class: "tag", text: "Em breve" })))),
    ),
  );
  $("panel-title").focus();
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
  return renderPanel(currentUser, notice);
}

function currentRoute() {
  const name = location.hash.slice(1);
  return ["login", "trocar-senha", "painel"].includes(name) ? name : "painel";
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
