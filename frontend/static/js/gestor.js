// Área do gestor, etapa 1: login, troca de senha e sair.
// Regras de acesso ficam na API. Aqui só se reage aos erros (code/message):
// - unauthenticated -> tela de entrar;
// - password_change_required -> tela de criar senha.
// Todo texto vindo da API entra por textContent (nunca innerHTML).

import { ApiError, authApi, NetworkError } from "./api.js";

const main = document.getElementById("main");
const actions = document.getElementById("topbar-actions");
const banners = document.getElementById("banners");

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

function message(kind, text) {
  return el("p", { class: `message message-${kind}`, role: kind === "error" ? "alert" : "status", text });
}

function setActions(...nodes) {
  actions.replaceChildren(...nodes);
}

function renderLogin(notice) {
  setActions();
  const errorBox = el("div", { id: "login-error" });
  const email = el("input", { id: "login-email", type: "email", name: "email", autocomplete: "username", required: true, placeholder: "nome@unistein.com.br" });
  const password = el("input", { id: "login-password", type: "password", name: "password", autocomplete: "current-password", required: true });
  const submit = el("button", { class: "btn btn-primary", type: "submit", text: "Entrar" });

  const form = el("form", {
    class: "auth-form", novalidate: true,
    onsubmit: async (event) => {
      event.preventDefault();
      errorBox.replaceChildren();
      if (!email.value.trim() || !password.value) {
        errorBox.append(message("error", "Preencha o e-mail e a senha."));
        return;
      }
      submit.disabled = true;
      try {
        const user = await authApi.login(email.value.trim(), password.value);
        routeAfterAuth(user);
      } catch (error) {
        password.value = "";
        errorBox.replaceChildren(message("error", describeError(error)));
        password.focus();
      } finally {
        submit.disabled = false;
      }
    },
  },
    el("div", { class: "field" }, el("label", { for: "login-email", text: "E-mail" }), email),
    el("div", { class: "field" }, el("label", { for: "login-password", text: "Senha" }), password),
    submit,
    el("p", { class: "hint", text: "Esqueceu a senha? Peça ao administrador principal para redefini-la." }),
  );

  main.replaceChildren(
    el("section", { class: "card auth-page", "aria-labelledby": "login-title" },
      el("h1", { id: "login-title", tabindex: "-1", text: "Entrar na área do gestor" }),
      el("p", { class: "muted", text: "Use o e-mail e a senha informados pelo administrador principal." }),
      notice ? message("info", notice) : null,
      errorBox,
      form,
    ),
  );
  email.focus();
}

const RULES = [
  ["8 caracteres ou mais", (v) => v.length >= 8],
  ["pelo menos uma letra e um número", (v) => /[A-Za-z]/.test(v) && /\d/.test(v)],
];

function renderChangePassword(user) {
  const current = el("input", { id: "cp-current", type: "password", autocomplete: "current-password", required: true });
  const next = el("input", { id: "cp-new", type: "password", autocomplete: "new-password", required: true, "aria-describedby": "cp-rules" });
  const confirm = el("input", { id: "cp-confirm", type: "password", autocomplete: "new-password", required: true });
  const errorBox = el("div", { id: "cp-error" });
  const rules = el("ul", { id: "cp-rules", class: "auth-rules" });
  const paintRules = () => {
    rules.replaceChildren(...RULES.map(([label, test]) => {
      const ok = test(next.value);
      return el("li", { "data-ok": ok, text: `${ok ? "✓" : "•"} ${label}` });
    }));
  };
  next.addEventListener("input", paintRules);
  paintRules();

  const submit = el("button", { class: "btn btn-primary", type: "submit", text: "Salvar e continuar" });
  const form = el("form", {
    class: "auth-form", novalidate: true,
    onsubmit: async (event) => {
      event.preventDefault();
      errorBox.replaceChildren();
      if (next.value !== confirm.value) {
        errorBox.append(message("error", "As senhas não são iguais. Digite de novo."));
        confirm.focus();
        return;
      }
      submit.disabled = true;
      try {
        await authApi.changePassword(current.value, next.value);
        setActions();
        routeTo("painel", "Senha criada. Bem-vindo à área do gestor.");
      } catch (error) {
        // A API diz o que falhou (senha atual, força, igual à anterior).
        if (error instanceof ApiError && error.code === "unauthenticated") {
          routeTo("login", "Sua sessão expirou. Entre novamente.");
          return;
        }
        errorBox.replaceChildren(message("error", describeError(error)));
      } finally {
        submit.disabled = false;
      }
    },
  },
    el("div", { class: "field" }, el("label", { for: "cp-current", text: "Senha temporária" }), current),
    el("div", { class: "field" }, el("label", { for: "cp-new", text: "Nova senha" }), next, rules),
    el("div", { class: "field" }, el("label", { for: "cp-confirm", text: "Confirmar nova senha" }), confirm),
    submit,
  );

  setActions(el("button", { class: "btn btn-ghost", type: "button", onclick: logout, text: "Sair" }));
  main.replaceChildren(
    el("section", { class: "card auth-page", "aria-labelledby": "cp-title" },
      el("h1", { id: "cp-title", tabindex: "-1", text: "Crie sua senha" }),
      el("p", { class: "muted", text: `Olá, ${user.name}. Sua conta foi criada com uma senha temporária. Crie uma senha só sua para continuar.` }),
      errorBox,
      form,
    ),
  );
  current.focus();
}

function renderPanel(user, notice) {
  setActions(
    el("span", { class: "muted", text: user.name }),
    el("button", { class: "btn btn-ghost", type: "button", onclick: logout, text: "Sair" }),
  );
  main.replaceChildren(
    el("section", { class: "card", "aria-labelledby": "panel-title", style: "padding: 24px" },
      notice ? message("ok", notice) : null,
      el("div", { class: "panel-head" },
        el("h1", { id: "panel-title", tabindex: "-1", text: `Olá, ${user.name}` }),
      ),
      el("p", { class: "muted", text: user.role === "owner" ? "Administrador principal" : "Gestor" }),
      el("p", { text: "Indicadores, cadastros e usuários chegam nas próximas etapas." }),
      el("p", {}, el("a", { href: "/", text: "Registrar manutenção" })),
    ),
  );
  document.getElementById("panel-title").focus();
}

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

// ---------------------------------------------------------------- rotas

function routeTo(name, notice) {
  const next = `#${name}`;
  if (location.hash === next) return render(name, notice);
  location.hash = next;
  // hashchange chama render; passamos o aviso por variável de módulo.
  pendingNotice = notice ?? null;
  return undefined;
}

let pendingNotice = null;
let currentUser = null;

async function render(name, notice = pendingNotice) {
  pendingNotice = null;
  banners.replaceChildren();
  if (name === "login") return renderLogin(notice);

  try {
    currentUser = currentUser ?? (await authApi.me());
  } catch (error) {
    currentUser = null;
    if (error instanceof ApiError && error.code === "unauthenticated") {
      return routeTo("login", "Entre com sua conta de gestor para acessar essa área.");
    }
    banners.append(message("error", describeError(error)));
    return undefined;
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

// Ao entrar: se houver sessão válida, vai direto ao painel; senão, pede login.
render(location.hash ? currentRoute() : "painel");
