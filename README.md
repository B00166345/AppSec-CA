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

## Roles and management

New accounts receive the `customer` role. Customers can update their profile, create/read their own comments, view their own orders, and cancel only their own orders while they remain `Processing`. Admins can create, read, update and delete products and journal articles, and moderate comments. Server handlers enforce roles/ownership, POST, and CSRF checks; hidden or absent UI controls are not the access-control boundary.

To grant the first administrator locally, set `ADMIN_EMAIL` to an already registered account email and `ADMIN_SETUP_KEY` to a random secret of at least 24 characters in the Laragon/Apache environment, restart Apache, sign in as that account, then use the “Local admin setup” form on the account page. Remove/unset the setup secret afterward. Never add a default admin password or let public registration select a role.

The SQLite schema is migrated additively to add `users.role` and `orders.address` while preserving existing records. Existing database snapshots should be backed up before testing migrations.

## Roles and management

All new signups receive the `customer` role. Customers can update their profile, create/read their comments, delete only their own comments, view only their own orders, and cancel only their own orders while status is `Processing`. Admins can create, read, update and delete products and journal articles, and moderate comments. Server handlers enforce these rules along with POST and CSRF validation.

To enable the first admin locally, create an account using the intended admin email. In Laragon, set Apache environment variables `ADMIN_EMAIL` to that exact email and `ADMIN_SETUP_KEY` to a random secret of at least 24 characters, then restart Apache. Sign in to that account, enter the setup key in the account page's Local Admin Setup panel, and then remove/unset the setup secret. Do not expose the setup key or set it on a public server.

The SQLite schema adds `users.role` and `orders.address` using additive migrations to preserve existing records. Back up `storage/northform.sqlite` before testing with an existing database.

## Administrator setup in Laragon

Create a normal account with the email you want to administer. In Laragon, open **Menu → Apache → httpd.conf** and add these lines in the server configuration, replacing the example values:

```apache
SetEnv ADMIN_EMAIL admin@example.test
SetEnv ADMIN_SETUP_KEY replace-with-a-long-random-secret-at-least-24-characters
```

Restart Apache, sign in to that account, then use **Local Admin Setup** on the account page and enter the key. After the role is enabled, remove the two `SetEnv` lines and restart Apache again. The admin role remains in SQLite; the setup key is only needed for initial activation.
