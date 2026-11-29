# 🥭 MangoShop

A simple, good-looking Django shop demo.

## Features

- 🛍️ Product catalog with category filters and live search
- 🛒 Session-based cart (add / remove / checkout)
- 👤 Register, log in / log out, editable profile
- 🔑 Forgot-password flow (reset emails print to the server console in dev)
- 🎫 Support tickets (submit + history per user)

## Run it

```bash
pip install django
python manage.py migrate
python manage.py seed        # optional demo products
python manage.py runserver
```

Then open http://127.0.0.1:8000/

Optional admin access:

```bash
python manage.py createsuperuser
# then visit /admin/
```


## Community and API

After migrating, run `python manage.py seed_community` to load the starter articles and welcome discussion.

- Open `/community/` to search the blog and forum. Sign in to post, reply, or save a thread.
- In Django admin, publish blog posts by setting their publication date or using **Publish selected drafts**. Forum moderators can pin, close, or hide threads and hide replies.
- Open `/api/` for the API guide and browser explorer. JSON endpoints are versioned under `/api/v1/`.
- The API uses the existing Django session. Send JSON with a matching CSRF cookie and `X-CSRFToken` header for write requests. Account resources use the current user or session. Staff record endpoints also require the relevant model view permission.


## Account and shopping tools

- The account dashboard at `/account/` brings together shopping activity, saved content, and open support tickets.
- Open a ticket to continue its conversation or change its status. Staff add replies in the ticket editor in Django admin.
- The API explorer supports custom GET requests, query parameters, a list of recent requests, and copying JSON. The guide documents dashboard, ticket message, and helpful vote endpoints.


## Discovery, lists, and product alerts

- `/discover/` uses recent and saved products to suggest in-stock items, with separate shelves for popular products and deals.
- Create private shopping lists at `/lists/`. Share a read-only view with a link, or turn sharing off to revoke the link.
- Set price or stock alerts from a product page. `/alerts/` shows current changes in the app and lets you mark them as seen.
