# Guia de Desenvolvimento

Este guia reúne os padrões de código, ferramentas de lint e formatação e o fluxo de trabalho adotado no repositório **Daily Task**.

## Ferramentas e comandos

O `Makefile` na raiz centraliza os principais comandos de desenvolvimento:

| Comando | Descrição |
| --- | --- |
| `make lint` | Executa `flake8`, `black --check .` e `isort --check-only --profile black .`. |
| `make format` | Formata o código com `black .`, `isort --profile black .` e valida com `flake8`. |
| `make docs-serve` | Inicia o servidor local do MkDocs para visualização em tempo real. |
| `make docs-build` | Gera os arquivos estáticos da documentação com `mkdocs build --strict`. |

## Configuração de lint e formatação

- **Black e Isort:** configurados com perfil compatível (`[tool.isort] profile = "black"` em `pyproject.toml`).
- **Flake8:** configurado em `.flake8` com `max-line-length = 88`, ignorando `E203, W503, E704` e excluindo `migrations`.
- **Pre-commit:** o arquivo `.pre-commit-config.yaml` executa verificações de AST, conflitos, chaves privadas/credenciais AWS, fim de arquivo, espaços em branco, `black`, `flake8` e `isort`.

Para ativar os hooks localmente:

```bash
poetry run pre-commit install
```

## Padrões de código e arquitetura

- **Zero comentários no código:** o código deve expressar intenção por meio de nomenclatura descritiva, tipagem e funções pequenas e coesas.
- **Sem emojis:** não utilizar emojis em código, templates, logs, mensagens de interface ou documentação. Usar ícones do Bootstrap (`bi-*`) e badges na UI quando necessário.
- **Separação de camadas:** manter responsabilidades isoladas entre `views` (camada HTTP), `services` (regras de negócio, sem acoplamento a `HttpRequest`) e `models` (persistência e consultas).
- **Consultas otimizadas:** usar `select_related`, `prefetch_related` e índices adequados para evitar consultas N+1.

## Branches e commits

- **Branches em inglês:** criar sempre a partir da `master` atualizada seguindo o padrão `feat/...`, `fix/...`, `refactor/...`, `docs/...` ou `chore/...`.
- **Commits convencionais:** escrever em inglês, em uma única linha, de forma atômica e focada em cada etapa do PR (ex.: `feat(task): ...`, `fix(security): ...`, `docs(guides): ...`).
