# Manter utilitários CSS próprios do Dashboard sem pipeline Tailwind

O Dashboard de estudos utiliza utilitários visuais com prefixo `tw-` em conjunto com Bootstrap 5, mas o projeto não possui pipeline Node/npm nem compilação Tailwind. Decidimos manter esses utilitários em um arquivo estático dedicado (`task/static/task/css/dashboard.css`), protegido por um teste automatizado de contrato CSS (`find_undefined_utility_classes`), em vez de introduzir toolchain JavaScript ou reescrever todo o Dashboard em Bootstrap. Isso preserva zero build step no Django/WhiteNoise e permite modularizar os cards do Dashboard incrementalmente sem risco de classes órfãs quebrarem o layout.

## Considered Options

- **Adicionar Tailwind CLI ou CDN**: introduziria dependência de build Node/npm ou script externo em produção apenas para o Dashboard.
- **Reescrever todo o Dashboard para Bootstrap 5 puro**: exigiria refatorar mais de 1.100 linhas de `home.html` de uma só vez, aumentando o risco de regressões visuais antes da modularização planejada.
- **Arquivo estático dedicado (`dashboard.css`) com teste de contrato**: mantém a stack 100% Python/Django e garante em CI que nenhuma classe `tw-*` usada nos templates fique sem definição CSS.
