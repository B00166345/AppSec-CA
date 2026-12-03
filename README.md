# North / Form — framework-free PHP commerce demo

A responsive storefront built with plain PHP, SQLite, HTML, and CSS. No framework or Composer dependencies are required.

## Run locally

Requirements: PHP 8.1+ with PDO SQLite enabled.

```sh
php -S 127.0.0.1:8000
```

Open http://127.0.0.1:8000. SQLite tables and sample content are created automatically in `storage/northform.sqlite` on first request.

## Features

- Editorial landing page, product catalog, category filters and search
- Product detail, session cart, quantity updates and demo checkout
- Account registration, login, profile editing and order history
- Password reset flow (a development link is shown in the reset screen)
- Journal articles and signed-in reader comments
- Public JSON API for products and journal, with query filters and health endpoint
- Newsletter UI, CSRF tokens, password hashing, prepared SQL, responsive layout

## API

- `/?api=health`
- `/?api=products`
- `/?api=products&q=lamp&category=Objects`
- `/?api=articles`
- `/?api=articles/1`

The `api` query form works with PHP's built-in server. For pretty `/api/...` URLs, use the included Apache rewrite rules.

## Production notes

This is a local/demo shop. Checkout records an order but does not process a real payment. The reset flow deliberately exposes a one-time development link rather than sending email. Before production, configure transactional email, a payment provider, HTTPS, rate limiting, secure cookie flags, deployment secrets and an appropriate privacy/retention policy.
