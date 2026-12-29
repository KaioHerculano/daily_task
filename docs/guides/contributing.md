# Guia de Contribuição

Este guia explica como propor alterações, gerenciar planos em `docs/plans/` e abrir Pull Requests no **Daily Task**.

## Ciclo de vida dos planos

Os roteiros técnicos do projeto ficam em `docs/plans/` e seguem três estados:

- `docs/plans/backlog/`: planos detalhados e aprovados aguardando início da execução.
- `docs/plans/in_progress/`: planos atualmente em desenvolvimento.
- `docs/plans/completed/`: planos finalizados, testados e integrados na `master`.

Ao iniciar um plano, mova o arquivo de `backlog/` para `in_progress/`. Ao concluir todos os PRs e verificações, mova-o para `completed/` e atualize `docs/plans/README.md` e `mkdocs.yml`.

## Passo a passo para contribuir

1. Atualize a branch `master` local e crie uma nova branch em inglês (`feat/...`, `fix/...`, `refactor/...`, `docs/...` ou `chore/...`).
2. Faça commits atômicos e focados seguindo Conventional Commits em inglês em uma única linha.
3. Garanta que não haja comentários no código nem emojis nos arquivos alterados.
4. Execute as validações locais antes de abrir o PR:

```bash
make lint
make test-coverage
make docs-build
```

## Checklist do Pull Request

Ao abrir um PR, utilize o template em `.github/PULL_REQUEST_TEMPLATE.md` e confirme:

- O código segue o guia de estilo (`flake8`, `black` e `isort` passam via `make lint`).
- Foram adicionados ou atualizados testes cobrindo as alterações (`make test-coverage` com mínimo de 80%).
- A documentação foi atualizada e validada com `make docs-build` sem warnings ou links quebrados.
- O código foi revisado antes do push.
