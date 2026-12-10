# Interface do gestor, autenticação e cadastros: decisões

Registrado em 09/12/2026. Estado: wireframes aprovados; próxima etapa é o protótipo funcional. A reestruturação do banco será feita primeiro no banco de teste.

## Escopo

Telas além da Tela 1 (registro de manutenção): login, indicadores (RF22–RF30, com gráficos), cadastro de técnicos, cadastro de máquinas e subconjuntos, e usuários.

## Acesso e perfis

- **Sem cadastro público.** Não existe tela "Criar conta". A tela pública de registro de manutenção continua aberta, sem login.
- O botão **"Entrar"** fica no **canto superior direito** da tela pública, seguindo o padrão mais comum.
- **Administrador principal (`owner`)**: único, criado por um comando no servidor na instalação (exemplo: `python -m app.create_owner`). Vê todas as telas de gestor e também a tela **Usuários**.
- **Gestor (`manager`)**: criado pelo administrador principal na tela Usuários. Vê Registrar, Indicadores, Técnicos e Máquinas.
- O administrador principal é identificado por uma coluna (`role`), não por "primeiro id cadastrado".
- A conta do administrador principal não pode ser desativada nem perder o perfil.
- A proteção vale na API: rotas de indicadores, cadastros e usuários conferem a sessão no servidor. Esconder abas no front-end não basta. A rota de registrar manutenção continua aberta.

## Tabela `users` (nova no DER)

`users (id, name, email, password_hash, role, active, must_change_password, last_login_at, created_at)`

| Coluna | Tipo / regra |
|---|---|
| `email` | único |
| `password_hash` | só o hash (bcrypt ou argon2), nunca a senha |
| `role` | `owner` ou `manager`; um único `owner`, garantido por índice único parcial (`WHERE role = 'owner'`) — proposto |
| `active` | boolean, NOT NULL, padrão `true`; desativar em vez de excluir |
| `must_change_password` | boolean, NOT NULL; `true` obriga a troca de senha no próximo login |
| `last_login_at` | atualizado a cada login; mostrado como "Último acesso" |

### Ciclo do `must_change_password`

- Conta criada pelo administrador principal com senha temporária: `true`.
- Gestor troca a senha no primeiro login: passa a `false`.
- Administrador principal usa "Redefinir senha": volta a `true`, com nova senha temporária.
- `owner` criado pelo comando no servidor: `false` se a senha foi definida pela própria pessoa no comando; `true` se o comando gerou uma senha temporária.
- Regra na API: com `true`, o login é aceito, mas toda rota protegida, exceto a de troca de senha, responde com erro próprio (exemplo: `PASSWORD_CHANGE_REQUIRED`). A tela apenas reage a esse erro e leva à troca de senha.

## Tela Usuários (só `owner`)

Lista com nome, perfil, situação e último acesso. Ações: criar gestor (nome, e-mail, senha temporária gerada), redefinir senha, desativar e reativar. **Sem histórico de ações na v1** (decidido).

## Desativar em vez de excluir

- Coluna `active` adicionada em `technicians`, `machines` e `subsets`.
- Item inativo some dos seletores da Tela 1, mas continua nos indicadores e no histórico.
- Item sem nenhuma manutenção ligada: a interface pode oferecer exclusão real, com aviso "Desfazer" por alguns segundos.

## Navegação e telas

- Menu lateral do gestor: Registrar, Indicadores, Cadastros (Técnicos, Máquinas) e, só para o `owner`, Administração (Usuários). Nome do usuário e "Sair" sempre visíveis.
- **Máquinas e subconj# Interface do gestor, autenticação e cadastros: decisões

Registrado em 09/12/2026. Estado: wireframes aprovados; próxima etapa é o protótipo funcional. A reestruturação do banco será feita primeiro no banco de teste.

## Escopo

Telas além da Tela 1 (registro de manutenção): login, indicadores (RF22–RF30, com gráficos), cadastro de técnicos, cadastro de máquinas e subconjuntos, e usuários.

## Acesso e perfis

- **Sem cadastro público.** Não existe tela "Criar conta". A tela pública de registro de manutenção continua aberta, sem login.
- O botão **"Entrar"** fica no **canto superior direito** da tela pública, seguindo o padrão mais comum.
- **Administrador principal (`owner`)**: único, criado por um comando no servidor na instalação (exemplo: `python -m app.create_owner`). Vê todas as telas de gestor e também a tela **Usuários**.
- **Gestor (`manager`)**: criado pelo administrador principal na tela Usuários. Vê Registrar, Indicadores, Técnicos e Máquinas.
- O administrador principal é identificado por uma coluna (`role`), não por "primeiro id cadastrado".
- A conta do administrador principal não pode ser desativada nem perder o perfil.
- A proteção vale na API: rotas de indicadores, cadastros e usuários conferem a sessão no servidor. Esconder abas no front-end não basta. A rota de registrar manutenção continua aberta.

## Tabela `users` (nova no DER)

`users (id, name, email, password_hash, role, active, must_change_password, last_login_at, created_at)`

| Coluna | Tipo / regra |
|---|---|
| `email` | único |
| `password_hash` | só o hash (bcrypt ou argon2), nunca a senha |
| `role` | `owner` ou `manager`; um único `owner`, garantido por índice único parcial (`WHERE role = 'owner'`) — proposto |
| `active` | boolean, NOT NULL, padrão `true`; desativar em vez de excluir |
| `must_change_password` | boolean, NOT NULL; `true` obriga a troca de senha no próximo login |
| `last_login_at` | atualizado a cada login; mostrado como "Último acesso" |

### Ciclo do `must_change_password`

- Conta criada pelo administrador principal com senha temporária: `true`.
- Gestor troca a senha no primeiro login: passa a `false`.
- Administrador principal usa "Redefinir senha": volta a `true`, com nova senha temporária.
- `owner` criado pelo comando no servidor: `false` se a senha foi definida pela própria pessoa no comando; `true` se o comando gerou uma senha temporária.
- Regra na API: com `true`, o login é aceito, mas toda rota protegida, exceto a de troca de senha, responde com erro próprio (exemplo: `PASSWORD_CHANGE_REQUIRED`). A tela apenas reage a esse erro e leva à troca de senha.

## Tela Usuários (só `owner`)

Lista com nome, perfil, situação e último acesso. Ações: criar gestor (nome, e-mail, senha temporária gerada), redefinir senha, desativar e reativar. **Sem histórico de ações na v1** (decidido).

## Desativar em vez de excluir

- Coluna `active` adicionada em `technicians`, `machines` e `subsets`.
- Item inativo some dos seletores da Tela 1, mas continua nos indicadores e no histórico.
- Item sem nenhuma manutenção ligada: a interface pode oferecer exclusão real, com aviso "Desfazer" por alguns segundos.

## Navegação e telas

- Menu lateral do gestor: Registrar, Indicadores, Cadastros (Técnicos, Máquinas) e, só para o `owner`, Administração (Usuários). Nome do usuário e "Sair" sempre visíveis.
- **Máquinas e subconjuntos em uma tela só** (mestre e detalhe): lista de máquinas à esquerda, subconjuntos da máquina selecionada à direita.
- Técnicos: lista com busca (atalho `/`), filtro por função, situação e formulário em painel lateral (Esc fecha, Ctrl+Enter salva). Função escolhida entre as funções ativas de `technical_functions`.

## Indicadores (RF22–RF30)

- Interpretações confirmadas: **RF26 conta por subconjunto** (não componente); **RF29 e RF30 contam manutenções por técnico e por operador**.
- Filtros globais do painel: período (padrão: últimos 6 meses), máquina e tipo; "Limpar filtros".
- Cartões: total, corretivas e preventivas (com %). Gráficos: evolução mensal (corretiva e preventiva), por máquina, por subconjunto (10 mais frequentes, "ver todos", rótulo "Máquina › Subconjunto"), por técnico e por operador.
- Cada gráfico tem "Ver tabela" como alternativa acessível; cores não são o único meio de distinção.
- Contagens feitas no servidor (`GROUP BY`); o navegador recebe só totais (RNF06).
- Mostrar horário da última atualização e botão de recarregar.

## Fora desta etapa / em aberto

- Cadastro de funções técnicas: ainda não decidido onde fica (seção dentro de Técnicos ou só no banco).
- Transferência do papel de `owner` para outra pessoa: não prevista na v1.untos em uma tela só** (mestre e detalhe): lista de máquinas à esquerda, subconjuntos da máquina selecionada à direita.
- Técnicos: lista com busca (atalho `/`), filtro por função, situação e formulário em painel lateral (Esc fecha, Ctrl+Enter salva). Função escolhida entre as funções ativas de `technical_functions`.

## Indicadores (RF22–RF30)

- Interpretações confirmadas: **RF26 conta por subconjunto** (não componente); **RF29 e RF30 contam manutenções por técnico e por operador**.
- Filtros globais do painel: período (padrão: últimos 6 meses), máquina e tipo; "Limpar filtros".
- Cartões: total, corretivas e preventivas (com %). Gráficos: evolução mensal (corretiva e preventiva), por máquina, por subconjunto (10 mais frequentes, "ver todos", rótulo "Máquina › Subconjunto"), por técnico e por operador.
- Cada gráfico tem "Ver tabela" como alternativa acessível; cores não são o único meio de distinção.
- Contagens feitas no servidor (`GROUP BY`); o navegador recebe só totais (RNF06).
- Mostrar horário da última atualização e botão de recarregar.

## Fora desta etapa / em aberto

- Cadastro de funções técnicas: ainda não decidido onde fica (seção dentro de Técnicos ou só no banco).
- Transferência do papel de `owner` para outra pessoa: não prevista na v1.