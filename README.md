---
title: ShopVista
emoji: 🛍️
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# ShopVista — Premium Django E-Commerce Basic Store

A complete, production-quality E-Commerce store built with Django 5+ utilizing standard MVT (Model-View-Template) architecture, SQLite database, and customized Bootstrap 5 styles. 

## Features

- **Authentication System**: Register, Login, Logout, and User profile view showing statistics (order count, total spent) and recent purchases.
- **Product Catalog**: Dynamic Home Page with hero, featured products, search capabilities using Q-objects, category filtering sidebar, and detail page with low/out-of-stock badges.
- **Review System**: Authenticated customers can add, edit, or delete reviews (1-5 star ratings + comments) on a per-product basis.
- **Database-Backed Shopping Cart**: Dynamic cart with real-time stock availability verification, item quantity increments/decrements, subtotal updates, and free shipping shortage trackers.
- **Order Management & Checkout**: Multi-field shipping details form leading to transactional order creation (`transaction.atomic`) with inventory reductions, invoice details, order history logging, and visual tracking timelines.
- **Console-Backed Emails**: Automatic order confirmation dispatch displayed directly in the server terminal log.
- **Custom Admin Panel**: Organized dashboards featuring inline orders management, image previews, search fields, list filters, and bulk status updates.
- **Automatic Seed Command**: Custom management utility to populate initial test users, product catalogs, and review entries.

---

## Tech Stack

- **Core**: Django 5.x, Python 3
- **Database**: SQLite (default, self-contained)
- **Frontend**: Bootstrap 5.3 via CDN, Google Fonts (Inter, Outfit), Bootstrap Icons, Custom CSS variables, and Vanilla Javascript.

---

## Directory Structure

```
Django-Ecommerce-Store/
├── accounts/                 # Authentication & profile views
├── cart/                     # Active shopping cart & quantity controls
├── orders/                   # Order placement, checkout, and histories
├── products/                 # Categories, products, and reviews catalog
├── static/                   # Styling and script modules
│   ├── css/
│   │   └── style.css         # Premium design system tokens
│   └── js/
│       └── main.js           # Auto-dim alerts and quantity steppers
├── templates/                # Global HTML structures and partial blocks
│   ├── base.html             # Master layout
│   ├── partials/             # Navbar and Footer pieces
│   ├── accounts/
│   ├── cart/
│   ├── orders/
│   └── products/
├── manage.py
├── requirements.txt
└── README.md
```

---

## Installation & Setup

Follow these steps to run ShopVista locally:

### 1. Clone & Prepare Directory
Navigate into the project root directory:
```bash
cd Django-Ecommerce-Store
```

### 2. Install Dependencies
Make sure Python is installed. Install the required libraries (Django and Pillow):
```bash
pip install -r requirements.txt
```

### 3. Run Database Migrations
Create and apply all schema tables for products, orders, cart, and authentication apps:
```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Seed Mock Data
Run the custom seed command to automatically create test users, catalog categories, products, and review logs:
```bash
python manage.py seed_data
```

### 5. Launch the Local Server
Start Django's built-in development server:
```bash
python manage.py runserver
```
Once started, access the store in your browser at: **[http://127.0.0.1:8000/](http://127.0.0.1:8000/)**

---

## Testing Credentials

The `seed_data` command registers two default credentials for quick testing:

### Customer Account (Shopping & Reviews)
- **Username**: `customer`
- **Password**: `password123`
- *Use this to browse, add to cart, review products, and place orders.*

### Administrator Account (Django Admin Panel)
- **Username**: `admin`
- **Password**: `password123`
- *Access the dashboard at [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/) to manage orders, products, and users.*
