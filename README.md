# North / Form — framework-free PHP commerce demo

A responsive storefront built with plain PHP, SQLite, HTML, and CSS. No framework or Composer dependencies are required.

## Code overview (version 0)

### Requests and pages

`index.php` starts the session and loads the app.

```php
session_start();
require __DIR__ . '/src/app.php';
```

`route()` in `src/actions.php` checks for an API request first, then a form action. Other requests go to a page handler and default to the home page. `src/pages.php` renders the shop, checkout, account and journal. The shared layout in `src/app.php` loads the stylesheet and the JavaScript that copies API links.

### Database and checkout

`db()` in `src/app.php` opens `storage/northform.sqlite` through PDO. On the first connection of a request, it enables foreign keys and calls `schema()` to create missing tables and seed an empty catalog or journal.

```php
         $pdo->exec('PRAGMA foreign_keys=ON');
         schema($pdo);
```

The cart lives in the session. At checkout, `place_order` looks up current prices in SQLite and saves the item summary, total and delivery address. It then clears the cart. Checkout records a demo order without charging the customer.

### Accounts and admin

`src/app.php` has the shared login, role and CSRF helpers. `src/actions.php` handles account and shop forms, checking POST and CSRF tokens before processing changes. `src/admin.php` renders the admin screen for editing products and articles and moderating comments.

### Public API

`api()` in `src/actions.php` returns JSON for the health check, product catalog and journal. The product endpoint shares its search and category filters with the shop.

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

## Security controls

- New passwords must contain 12–64 characters. Passwords use Argon2id when the PHP build supports it, otherwise bcrypt with a cost of 12.
- Login attempts are recorded in SQLite. Five incorrect attempts for an email address within 15 minutes create a 15-minute lock; locked and successful attempts are also recorded.
- Login and registration responses do not disclose whether an email address is registered. Login checks a stored dummy password hash for unknown addresses. The local demo reset link is shown for every submitted address; reset tokens are stored as SHA-256 hashes, expire after 30 minutes, and can be used once.
- Password reset updates the password and increments that account's session version in one SQLite transaction. Existing sessions for that account are rejected on their next request; other accounts are unaffected.
- Roles are read from SQLite on each request. Registration always assigns `customer`; the environment-backed setup can enable an administrator only while no administrator exists.
- Administrative catalog and moderation changes require the admin password again after 10 minutes. Failed login and authorization checks are recorded in SQLite.
- All POST requests require a server-generated CSRF token. Tokens rotate on login and logout. Session cookies use `HttpOnly`, `SameSite=Lax`, and `Secure` when HTTPS is active.
- Basket quantities are parsed as strict whole numbers and rejected outside the allowed range without changing the session cart.
- The root `.htaccess` disables directory listings, returns 404 for `src/`, `storage/`, dotfiles and other non-public paths, and permits only the front controller and `public/` assets. This protection requires Laragon Apache with `mod_rewrite` and `AllowOverride` enabled; PHP's built-in server does not read `.htaccess`.

The account lock period is 15 minutes. When bcrypt is used, passwords longer than 72 UTF-8 bytes are rejected to avoid bcrypt truncation.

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
