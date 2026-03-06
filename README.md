# ABONNET Inc. — Internet-based Subscriber Management System (ISMS)

Professional subscription management system for high-technology equipment and Internet line rentals (Montreal, QC).

## Tech stack

- **Backend:** Python 3, Flask
- **Database:** SQLite
- **Frontend:** Tailwind CSS (CDN), Jinja2 templates

## Setup

1. **Create a virtual environment and install dependencies:**

   ```bash
   python -m venv venv
   # Windows (PowerShell):
   .\venv\Scripts\Activate.ps1
   # Windows (cmd) / macOS / Linux:
   # source venv/bin/activate  (or venv\Scripts\activate on Windows cmd)
   pip install -r requirements.txt
   ```

2. **Seed the database (creates demo users and data; required after schema changes):**

   ```bash
   python seed_db.py
   ```
   If you had an existing database from before the UML refactor, delete `isms.db` first so tables are recreated, then run `seed_db.py`.

   Default logins after seeding:
   - **Advisor:** username `advisor`, password `advisor123`
   - **Client portal:** username `client1`, password `client123`

3. **Run the application:**

   ```bash
   python run.py
   ```

   Open http://127.0.0.1:5000 in a browser. You will be redirected to the login page.

## Features

- **User authentication:** Username/password login for Advisors (staff) and Clients.
- **Clients:** Three types — Particular (individual), Business, Government Agency. Create clients and optionally a portal login.
- **Contracts:** 12‑month annual leases. Open new contracts, renew expiring ones, terminate at any time. Contract history is kept in the database.
- **Equipment:** Rental inventory for Computers and Modems. “Deliver equipment” assigns items to an active contract.
- **Invoices:** Generate monthly or annual invoices. GST (5%) and QST (9.975%) applied automatically. Payment methods: Credit Card, Check, Direct Debit. All fees non-refundable. Generate tax receipts for paid invoices (view or download).
- **Advisor dashboard:** Expiring contracts (90 days), equipment summary, quick links to clients, contracts, equipment, invoices, reports.
- **Client portal:** View active leases and download invoices/tax receipts.
- **Reports:** Statistics (contracts, clients, invoices, equipment) with a print option.

## UML-aligned architecture

- **Client hierarchy:** Base `Client` with subclasses `Particular` and `Enterprise`.
- **Order workflow:** A Contract is inscribed by an `Order`; `Line_Order` predicts equipment (type/quantity).
- **Supplier & Delivery:** `Supplier` delivers equipment; `Delivery` records supplier + equipment + contract.
- **Invoice composition:** `Invoice` is composed of `Line_Invoice` rows; each line can have 0–2 `Tax` objects (GST, QST). `Line_Invoice` is built from `Access_History` records.
- **Payment hierarchy:** `Payment` base with subclasses `CreditCard`, `Cash`, `DirectWithdrawal`.
- **Access history:** Client portal can view access history; records feed into invoice line items.

## Project layout

```
├── app/
│   ├── __init__.py    # App factory, Flask-Login, blueprints
│   ├── auth.py        # Login / logout
│   ├── main.py        # Dashboard
│   ├── contracts.py   # Open, renew, terminate, history
│   ├── clients.py     # Client CRUD
│   ├── equipment.py   # Inventory and delivery
│   ├── invoices.py    # Billing, payments, tax receipts
│   ├── reports.py     # Statistics and printing
│   ├── models.py      # User, Client, Contract, Equipment, Invoice, TaxReceipt
│   └── decorators.py  # advisor_required, client_required
├── templates/         # Jinja2 HTML (base, auth, dashboard, contracts, clients, equipment, invoices, reports)
├── config.py
├── run.py
├── seed_db.py
├── requirements.txt
└── README.md
```

Database file: `isms.db` (created in the project root on first run).

## Configuration

- **Secret key:** Set environment variable `SECRET_KEY` in production.
- **Database:** Set `DATABASE_URL` for a different database (e.g. PostgreSQL). Default is SQLite at `isms.db`.

---

## Deploy live (Render)

Get the app on the internet in a few minutes. The `render.yaml` blueprint includes a **free PostgreSQL database** so your data persists across deploys.

### 1. Put the project on GitHub

From the project root:

```bash
git init
git add .
git commit -m "Initial commit – ABONNET ISMS"
```

Create a new repository on [GitHub](https://github.com/new) (e.g. `btm-495-project`), then:

```bash
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git branch -M main
git push -u origin main
```

(`venv/` and `*.db` are in `.gitignore` and won’t be pushed.)

### 2. Deploy on Render

1. Go to [render.com](https://render.com) and sign up (free).
2. Click **New → Blueprint**.
3. Connect your GitHub account and select the repo you just pushed.
4. Render will read `render.yaml` and create:
   - A **PostgreSQL** database (`abonnet-isms-db`)
   - A **Web Service** (`abonnet-isms`) with `DATABASE_URL` and a generated `SECRET_KEY`
5. Click **Apply**. Render will build, run `python seed_db.py`, and start the app.
6. When the deploy finishes, open your service URL (e.g. `https://abonnet-isms.onrender.com`). You’ll see the login page.

**Demo logins** (from the seed): **advisor** / **advisor123** and **client1** / **client123**.

**Note:** On the free tier the app may spin down after inactivity; the first request after that can take 30–60 seconds.

**Other hosts:** The app can also run on Railway, Fly.io, or any platform that supports a Python app and:  
`gunicorn --bind 0.0.0.0:$PORT wsgi:application`
