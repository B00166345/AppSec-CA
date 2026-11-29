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
