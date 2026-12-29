# Plano 04: Boas Praticas Open Source, CI e Cobertura de Testes

## Objetivo
Elevar o padrao de apresentacao do repositorio para recrutadores e contribuidores open source: corrigir inconsistencias de onboarding (`.env.example`, `README.md`, `Makefile`), ativar verificacoes reais de lint no CI, limpar dependencias, adicionar `LICENSE` e cobrir modulos hoje sem testes.

## Diretrizes Aplicaveis
- Nao utilizar emojis em codigo, logs, templates ou documentacao.
- Nao escrever comentarios no codigo; usar nomenclatura descritiva e tipagem.
- Commits convencionais em ingles em uma unica linha.

## Escopo e Arquivos Afetados
- `.env.example`
- `README.md`
- `Makefile`
- `pyproject.toml`
- `requirements.txt`
- `.gitignore`
- `.github/workflows/ci.yml`
- `LICENSE`
- `utils/test/test_security.py`
- `app/test/test_tasks.py`
- `accounts/test/test_auth.py`

---

## Roteiro de PRs e Checklist de Execucao

### PR 1: Correcao de Onboarding (`.env.example`, `README.md`, `Makefile` e Higiene)
- [ ] Corrigir `.env.example`:
  - `POSTGRES_HOST=daily_task_db` (alinhado ao `docker-compose.yml`)
  - `EMAIL_PORT=587` (evitar `ValueError` no `cast=int` em `settings.py`)
  - `BASE_URL=http://localhost:8002` e `CSRF_TRUSTED_ORIGINS=http://localhost:8002` como padrao de desenvolvimento local.
- [ ] Atualizar `README.md`:
  - Corrigir badge de versao do Django para `5.2`.
  - Corrigir secao de banco de dados (PostgreSQL via Docker Compose / local, removendo mencao desatualizada a SQLite).
  - Atualizar porta de acesso Docker para `http://localhost:8002` e alinhar o bloco `.env` de exemplo.
- [ ] Reescrever `Makefile` especifico para o `daily_task`:
  - Remover referencia a `"Makefile projeto Api-Shipay"`.
  - Remover sintaxe Windows (`>nul 2>&1`) e comandos inexistentes (`db_population`, `seed_roles`, `seed_claims`, `seed_users`).
  - Adicionar target `lint` (`flake8`, `black --check .`, `isort --check-only .`) alinhado ao `README.md`.
  - Atualizar `MIN_COVERAGE` de `50` para `80`.
- [ ] Adicionar `LICENSE` (MIT) na raiz do repositorio e incluir `.DS_Store` no `.gitignore`.
- Commits sugeridos:
  - `docs(env): align .env.example and README with docker-compose configuration`
  - `chore(makefile): rewrite Makefile for daily_task and add lint target`
  - `chore(repo): add MIT LICENSE and ignore .DS_Store`

### PR 2: Limpeza de Dependencias e Pipeline de CI Real
- [ ] Atualizar `pyproject.toml`:
  - Adicionar `flake8`, `black` e `isort` ao grupo `dev`.
  - Remover `django-bootstrap5` (nao utilizado em `INSTALLED_APPS`) e pacotes redundantes de env (`dotenv`, `python-dotenv`, mantendo apenas `python-decouple`).
- [ ] Regerar `poetry.lock` e atualizar (ou documentar remocao de) `requirements.txt` para evitar divergencias.
- [ ] Atualizar `.github/workflows/ci.yml` para executar `make lint` antes de `make test-coverage` no job `Run Lint & Tests`.
- Commits sugeridos:
  - `chore(deps): add dev linters and remove unused dependencies`
  - `ci(github): run make lint step in CI workflow`

### PR 3: Fechamento de Lacunas de Testes em Fluxos Criticos
- [ ] Criar `utils/test/test_security.py` testando `mask_email` (emails padrao, locais curtos, dominios curtos, `None`, string vazia, formatos invalidos).
- [ ] Criar `app/test/test_tasks.py` testando `send_email_task` (envio texto puro, envio com alternativa HTML, log com email mascarado e propagacao de falha para retry).
- [ ] Criar `accounts/test/test_auth.py` testando `RegisterView` (GET autenticado/anonimo, POST valido com criacao de `UserProfile` e login, POST invalido), `LoginView` e `AsyncPasswordResetForm.send_mail` (enfileiramento em `send_email_task`).
- Commits sugeridos:
  - `test(utils): add unit tests for mask_email security helper`
  - `test(email): add unit tests for send_email_task`
  - `test(accounts): add integration tests for registration, login, and async password reset`

---

## Criterios de Verificacao
- `make lint` passa sem erros.
- `make test-coverage` atinge pelo menos `80%` de cobertura com todos os testes passando.
- Novo colaborador consegue subir o ambiente Docker seguindo literalmente o `README.md` e `.env.example` sem erros de configuracao.
