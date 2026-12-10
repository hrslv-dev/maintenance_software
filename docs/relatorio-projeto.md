# Relatório do projeto CMMS (Maintenance Software)

**Data da revisão:** 10/12/2026 · **Branch:** `develop` · **Último commit:** `67ab39a` (Tela de indicadores finalizada)

## 1. Resumo

O CMMS registra e acompanha manutenções industriais. A Tela 1 (`/`) é pública e
registra manutenções. A área do gestor (`/gestor`) tem login, troca de senha,
técnicos e funções, máquinas e subconjuntos, usuários (só owner) e indicadores.

**Veredicto:** ainda **não está pronto para produção**. A base técnica é sólida
(camadas bem separadas, testes e autenticação bem tratados), mas há bloqueios
abertos: o banco real está desalinhado, há dois bugs conhecidos em validação, não
há processo de migração nem de deploy, e faltam proteções básicas de servidor.
Esses pontos estão na seção 5.

## 2. Estado atual

| Item | Situação |
|---|---|
| Testes do backend | 446 passed, 0 xfailed (`venv/bin/pytest`) |
| Testes do frontend | 23 passed (`npm test`, `node --test`) |
| Árvore de trabalho | limpa (tudo commitado) |
| Banco de testes `cmms_test` | esquema completo, com `active`, `users`, `sessions` |
| Banco real `cmms` | **desalinhado** (pendência de 24/11/2026, ver §5) |

## 3. Como o projeto foi construído

O trabalho seguiu fases pequenas, cada uma com testes antes da tela.

1. **Base e Tela 1.** Modelos SQLAlchemy, repositórios genéricos, Services com
   `unit_of_work`, rotas de máquinas, técnicos, operadores e manutenções. Tela 1
   com cronômetro, validações e lista de subconjuntos.
2. **Autenticação (fase 1 do gestor).** Login com cookie de sessão opaco (só o
   hash SHA-256 vai ao banco), argon2 para senhas, expiração por inatividade (8 h) e
   absoluta (12 h), troca obrigatória de senha, `create_owner` por linha de comando.
3. **Cadastros (fase 2).** Funções técnicas, técnicos, máquinas e subconjuntos,
   com "desativar em vez de excluir". Técnico, máquina ou subconjunto inativo não
   entra em registro novo (`422 inactive_item`).
4. **Usuários (fase 3).** Criar gestor com senha temporária gerada pelo servidor,
   redefinir senha (encerra as sessões), ativar e desativar. A conta owner é
   protegida.
5. **Indicadores (fase 4).** `GET /manager/indicators` com contagens em `GROUP BY`
   no banco, período máximo de 24 meses e filtros de máquina e tipo.
6. **Interface.** Ajustes de usabilidade pelas heurísticas de Nielsen na Tela 1 e
   no gestor. Ícones em SVG sprite, textos sempre por `textContent`, sem
   `innerHTML` com dados da API.

## 4. Pontos fortes

- **Arquitetura em camadas** conforme o CLAUDE.md: API, schemas, services, domínio,
  repositórios, models e infraestrutura. Regras puras ficam em `app/domain/`, sem
  ORM nem HTTP.
- **Contrato de erro estável** `{code, message, details}`, mapeado em um único
  lugar (`api/error_handlers.py`).
- **Transação centralizada** em `unit_of_work`. Repositórios só fazem `flush`.
- **Segurança de sessão:** token opaco, hash no banco, cookie `HttpOnly` e
  `SameSite=Strict`, verificação de senha com tempo equalizado para contas
  inexistentes.
- **Testes reais de banco:** o `conftest` sobe um PostgreSQL descartável. Há teste
  que impede a suíte de tocar outro banco (`test_safety.py`).
- **Frontend sem dependências:** HTML, CSS e JS puros, com lógica testada em
  módulos separados.

## 5. Achados da revisão

### 5.1 Bloqueiam a produção

| # | Achado | Efeito | Ação sugerida |
|---|---|---|---|
| 1 | Banco `cmms` ainda aceita `NULL` em `maintenance.finished_at` e `elapsed_time` (`docs/pendencia-alinhamento-banco.md`) | Escrita direta no banco pode gravar manutenção sem fim | Owner executa o SQL de conferência e alinhamento, com autorização explícita |
| ~~2~~ | ~~Caractere NUL em `description` vira erro 500~~ | **Corrigido:** o schema recusa o NUL com 422 | — |
| ~~3~~ | ~~`true` como id era convertido para `1`~~ | **Corrigido:** ids usam `StrictInt`; booleano vira 422 | — |
| 4 | Não há migrações. O esquema é aplicado com scripts SQL manuais (`docs/sql`, só para `cmms_test`) | Produção não é reproduzível nem versionada | Adotar Alembic ou equivalente, com baseline do esquema atual |
| 5 | Sem limite de tentativas no `POST /auth/login` | Força bruta contra contas | Limitar por IP e por e-mail (ou proxy com rate limit) |
| 6 | `SESSION_COOKIE_SECURE` vem `false` por padrão | Cookie sem `Secure` se o ambiente não definir a variável | Tornar `true` o padrão em produção e exigir HTTPS |
| 7 | Sessões expiradas nunca são apagadas (`delete_expired` não é chamado) | Tabela `sessions` cresce sem limite | Job periódico ou limpeza no login |

### 5.2 Riscos médios

| # | Achado | Ação sugerida |
|---|---|---|
| 8 | `POST /operators` e `POST /maintenances` são públicos (decisão da Tela 1) | Confirmar se é aceitável; considerar limite de criação de operadores |
| 9 | Unicidade de nomes (técnico, função, máquina, subconjunto) é checada só na aplicação. Não há `UNIQUE` no banco para máquina e subconjunto, e o índice do owner único ficou só proposto | Índices únicos no banco, com autorização; a checagem de aplicação continua como primeira linha |
| 10 | `/docs` e `/openapi.json` ficam abertos por padrão | Desligar em produção (`docs_url=None` ou protegido) |
| 11 | Não há Dockerfile, processo de deploy, health check, log estruturado nem política de backup | Definir ambiente, processo supervisor, backup do PostgreSQL e logs |
| 12 | Dependências com faixas de versão e sem arquivo de lock | Gerar lock e fixar versões na imagem |
| 13 | `Config.make_connection` é código morto, com `print` e engolindo erros | Remover |
| 14 | As telas (Tela 1 e área do gestor) não têm testes automatizados de interface; só a lógica pura é testada | Pelo menos um teste de fumaça com navegador headless |
| 15 | Cobertura de código não é medida | Incluir `pytest-cov` no conjunto de desenvolvimento |

### 5.3 Inconsistências de documentação

| # | Achado | Ação |
|---|---|---|
| 16 | `README.md` está **vazio** | Escrever: pré-requisitos, variáveis do `.env` (sem valores), subir a API, criar o owner, rodar os testes |
| 17 | `ESTRUTURA.md` descreve pastas que não existem (`repositories/`, `infrastructure/persistence/`) | Atualizar à estrutura real |
| 18 | Há duas cópias de `decisoes-interface-gestor.md`, com conteúdo diferente (`docs/` e `docs/prototypes/`) | Manter uma só |
| 19 | `docs/tests.json` e `docs/Main.dc.html` não são referenciados em lugar nenhum | Confirmar se são úteis; remover o que não for |
| 20 | `docs/requirements.md` define RF22–RF28, mas as decisões tratam também RF29 e RF30 (por técnico e por operador) | Incluir RF29 e RF30 no requisito |

## 6. Checklist para produção

**Antes de qualquer implantação**
- [ ] Alinhar o banco real (item 1) com autorização do owner
- [x] Corrigir os dois xfails (itens 2 e 3)
- [ ] Adotar migrações versionadas (item 4)
- [ ] Limite de tentativas no login (item 5)
- [ ] Cookie `Secure` e HTTPS obrigatórios (item 6)
- [ ] Limpeza de sessões expiradas (item 7)
- [ ] Desligar `/docs` em produção (item 10)

**Para operar**
- [ ] Dockerfile ou processo equivalente, com `uvicorn` atrás de proxy reverso
- [ ] Backup e teste de restauração do PostgreSQL
- [ ] Logs de acesso e de erro, com health check
- [ ] Variáveis de ambiente fora do repositório (já é assim com o `.env`)
- [ ] README de implantação e de operação

**Para manutenção**
- [ ] Lock de dependências e atualização periódica
- [ ] Testes de interface para as telas do gestor
- [ ] Documentação atualizada (itens 16 a 20)

## 7. Próximos passos sugeridos

1. Corrigir os itens 2 e 3 (bugs de validação), que não dependem de decisão externa.
2. Pedir ao owner a autorização e a execução do alinhamento do banco (item 1).
3. Implementar o limite de login, a limpeza de sessões e a configuração segura
   por ambiente (itens 5 a 7 e 10).
4. Montar migrações, Docker e backup, e escrever o README (itens 4, 11 e 16).
5. Só então planejar a implantação em produção.

## 8. Limites desta revisão

- A revisão leu o código, a configuração e os testes. Não foi feito teste de
  carga, nem teste de segurança com ferramenta externa, nem inspeção do banco real.
- Os números de testes são da execução desta revisão (10/12/2026).
- A tela do gestor com sessão real não foi verificada no navegador nesta revisão.
