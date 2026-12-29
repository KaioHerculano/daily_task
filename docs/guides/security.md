# Guia de Segurança

Este documento descreve as práticas de segurança e configurações de hardening aplicadas no **Daily Task**.

## Rota do Django Admin

A rota do painel administrativo não fica fixa em `/admin/`. Em `app/settings.py`, a variável `ADMIN_URL` permite configurar um caminho customizado via ambiente:

```python
raw_admin_url = config("ADMIN_URL", default="admin/").strip().lstrip("/")
ADMIN_URL = raw_admin_url if raw_admin_url.endswith("/") else f"{raw_admin_url}/"
```

Em produção, recomenda-se definir um valor não óbvio para `ADMIN_URL`.

## Hardening HTTP e cookies em produção

Quando `DEBUG=False`, `app/settings.py` ativa automaticamente proteções de transporte e cookies:

- `SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")`
- `SECURE_SSL_REDIRECT` (habilitado por padrão via `config("SECURE_SSL_REDIRECT", default=True, cast=bool)`)
- `SESSION_COOKIE_SECURE = True`
- `CSRF_COOKIE_SECURE = True`
- `SECURE_HSTS_SECONDS = 31536000`
- `SECURE_HSTS_INCLUDE_SUBDOMAINS = True`
- `SECURE_HSTS_PRELOAD = True`

## Mascaramento de dados pessoais (PII) em logs

Para evitar exposição de endereços de e-mail completos em logs operacionais, o utilitário `mask_email` em `utils/security.py` mascara a parte local e o domínio mantendo apenas o mínimo necessário para depuração (por exemplo, `ka***o@gm***.com`).

## Cache, rate limiting e isolamento de dados

- **Cache:** quando `REDIS_CACHE_URL` está configurado, o Django utiliza `django.core.cache.backends.redis.RedisCache`; caso contrário, utiliza `LocMemCache` em desenvolvimento.
- **Rate limiting:** fluxos sensíveis utilizam controle de taxa apoiado no cache para mitigar abuso.
- **Isolamento por usuário (IDOR):** consultas e ações em matérias, tópicos, sessões e planos semanais são sempre filtradas pelo usuário autenticado (`request.user`).
- **Validação de entradas:** formulários, modelos e DTOs validam parâmetros de entrada antes da persistência ou envio ao provedor de IA.
