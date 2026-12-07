# CLAUDE.md Maintenance Software | Contexto, Arquitetura, Convenções, Restrições e Workflow. 

## 1. Contexto 
Maintenance Software voltado ao monitoramento de dados de manutenções industriais. 

Stack:
- Backend -> Python, SQLAlchemy, PostgreSQL, FastAPI, Pydantic e pytest
- Frontend -> HTML, CSS e JavaScript

Consultar docs/requirements.md para requisitos funcionais, não funcionais e regras de negócio. 

## 2. Architecture 
O projeto utiliza arquitetura em camadas (Layer Architecture). O objetivo é separar bem as responsabilidades de cada entidade nessas camadas. 

- API: Comunicação HTTP e tratamento de respostas 
- Schemas: validação e serialização de dados. 
- Services: casos de uso e controle transacional  
- Domain: Regras puras e exceções
- Repositories: consultas e persistência 
- Models: mapeamento ORM 
- Infraestructure : configuração de engine e sessões (conexão ao banco de dados)

### Dependecy Rules: 
- API utiliza Schemas e Services 
- Services utilizam Domain e Repositories 
- Schemas podem utilizar Domain 
- Domain não depende de ORM, banco ou HTTP 
- Não introduzir dependências circulares 
- Não implementar regras de negócio em repository 
- Centralizar commit/rollback na unidade de trabalho 
- Reutilizar GenericRepository e unit_of_work 

## 3. Conventions 
- Identificar técnicos em inglês
- Comunicação com o desenvolvedor em português 
- Preferir a API declarativa moderna do SQLAlchemy 
- Priorizar simplicidade e responsabilidade única
- Reutilizar padrões existentes antes de criar abstrações 
- Preservar contratos de erros da API: code, message e details. 

## 4. Restrictions
- Não alterar o banco real sem autorização explícita.
- Não executar migrações ou comandos destrutivos.
- Não expor credenciais ou conteúdo do .env.
- Não executar testes de escrita no banco real.
- Não alterar cardinalidades ou nomes do esquema
  aprovado sem autorização.
- Não reintroduzir entidades ou funcionalidades
  descartadas sem nova decisão do desenvolvedor.
- Não modificar a arquitetura ou adicionar frameworks
  sem aprovação.
- Não modificar este CLAUDE.md sem autorização.

## 5. Development Workflow 
- Atuar como engenheiro sênior orientando um júnior.
- Inspecionar os arquivos pertinentes à tarefa.
- Não presumir o estado do código ou do banco.
- Explicar causas, decisões e trade-offs relevantes.
- Planejar alterações pequenas e testáveis.
- Implementar somente o escopo solicitado.
- Validar alterações em ambiente isolado.
- Informar arquivos alterados, testes e pendências.
- Se solicitado apenas uma explicação, não editar código.

### Validation

A partir de backend/:

- Testes: venv/bin/pytest
- Unitários: venv/bin/pytest tests/unit
- Integração: venv/bin/pytest tests/integration

Nunca afirmar que um teste passou sem executá-lo.