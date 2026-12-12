# Marhaba — Riad & Local Guide Booking Platform

*摩洛哥庭院民宿与本地导游预订平台 · Plateforme de réservation de riads et de guides locaux*

**Comprehensive Practice 2 (Web + Database).** Marhaba is a web platform where travellers book
traditional Moroccan **riads** and **licensed local guides**. Tourists use the front end. Administrators
manage the system from the back end.

| | |
|---|---|
| Backend | Python 3.10+ · Flask 3 |
| Database | **MySQL 8 / MariaDB 10.4+ (XAMPP)** — database `marhabadb`, 13 tables · (SQLite only for the automated tests) |
| Frontend | Jinja2 templates · hand-written CSS (Moroccan blue design) · vanilla JavaScript |
| Charts & maps | **Apache ECharts** (Baidu) · **Leaflet** map with CARTO / OpenStreetMap / AutoNavi (高德) tiles · offline SVG fallbacks |
| Extras | ReportLab PDF + QR code · Open-Meteo weather (free, no key) · live chat & admin notifications (AJAX polling) |
| Payments | Simulated **Alipay / WeChat Pay / UnionPay** / card checkout (demo only, no real money) |
| Languages | English · Français · 简体中文 · العربية (right-to-left layout) |
| Tests | pytest: 147 unit and integration tests |

---

## 1. Setup with MySQL (main database)

**You need:** Python 3.10+ and **MySQL 8** or **MariaDB (XAMPP)** running on your computer.
(XAMPP: open the XAMPP Control Panel → MySQL → **Start**.)

> **Already have `marhabadb` from version 1 or 2?** Back it up first (Workbench → Server → Data Export).
> Then just run `python run.py`: it upgrades the database automatically and **keeps your data**
> (adds riad coordinates, the photo / message / review-photo tables, reply columns and guide accounts).

```bash
cd marhaba
python -m venv .venv
.venv\Scripts\activate                 # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py --setup-mysql             # FIRST TIME ONLY: asks for your MySQL root password,
                                        # creates database "marhabadb" + user, tables and demo data
python run.py                           # start the website
```

Open **http://127.0.0.1:5000**

| Role | Username | Password |
|---|---|---|
| Tourist (demo history: stays, a pending payment, a stay to review) | `tourist` | `Tourist123` |
| Administrator | `admin` | `Admin123` |
| Guide (Li Na, Marrakech — chat, own tours, replies) | `lina` | `Guide123` |
| Other guides | `youssef`, `salma`, `hassan`, … | `Guide123` |
| Other demo tourists | `lihua`, `sophie`, `john`, … | `Pass1234` |

* The connection is set in the file **`.env`**:
  `DATABASE_URL=mysql://marhaba:marhaba123@127.0.0.1:3306/marhabadb`
  Change it if your MySQL port, user or password is different
  (XAMPP root with no password: `mysql://root:@127.0.0.1:3306/marhabadb`).
* `python run.py` keeps your data. If the database is empty it creates the tables and demo data automatically.
* `python run.py --seed` resets everything to the demo data.
* In MySQL Workbench, refresh **SCHEMAS** to see the `marhabadb` database and its 13 tables.
* `marhaba/sql/schema_mysql.sql` = tables only. **`marhaba/sql/marhabadb_full.sql` = complete database (tables + all data)**:
  Workbench → Server → **Data Import** → *Import from Self-Contained File* → Start Import
  (it drops and recreates the tables, so back up first). Rebuild it with `python tools/build_full_dump.py your_dump.sql`.

If you prefer to create the database by hand instead of `--setup-mysql`:

```sql
CREATE DATABASE marhabadb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'marhaba'@'localhost' IDENTIFIED BY 'marhaba123';
GRANT ALL ON marhabadb.* TO 'marhaba'@'localhost';
```

## 2. Docker (Linux)

```bash
docker compose up --build      # MySQL 8 + web app; demo data is loaded on first start
```

## 3. Run the tests

```bash
python -m pytest -v
```

Each test gets its own temporary SQLite database (no MySQL needed for testing). Business rules are tested with a fixed "today"
so the results never depend on the date you run them.

## 4. Functional modules

| # | Module | Front end (tourist) | Back end (admin) |
|---|---|---|---|
| 1 | **Unified identity authentication** *(required)* | Register, log in by username or e-mail, profile, change password, **forgot password** (one-time e-mail link, 30 min) | Enable / disable accounts. Role-based access (`tourist` / `guide` / `admin`) |
| 2 | **Riad information management** *(required)* | Search by city, keyword, dates, guests and budget. Sort. Detail page | Riad CRUD with image upload. Room CRUD. Activate / deactivate |
| 3 | **Room booking** *(required)* | Live price & availability check (AJAX). Booking. Pay. Cancel | Booking list and filters. Confirm → complete → cancel workflow |
| 4 | **Local guide booking** *(required)* | Filter by city & language (e.g. Chinese-speaking guides). Book a day tour | Guide CRUD (licence numbers are unique). Bookings |
| 5 | **Reviews & ratings** *(self-selected)* | Rate 1–5★ only after a finished stay or tour, once per riad / guide | Hide / show / delete reviews |
| 6 | **Statistics dashboard + multilingual UI** *(self-selected)* | Switch between 4 languages, Arabic shown right-to-left | KPIs and 5 ECharts charts (bookings, revenue, payment methods, nationalities, status) |
| 7 | **Messaging & live notifications** *(version 3)* | Tourist ↔ guide chat on each tour booking, unread badge | Toast “New booking from Li Hua” without refreshing, notification bell |

### Version 3 features
| Feature | Where |
|---|---|
| Forgot password: enter your e-mail → one-time link (valid 30 min) → choose a new password | Log in → *Forgot password?* |
| Availability calendar (2 months, booked nights crossed out, price per night, weekend +10%) — click arrival then departure | Riad page |
| Photo gallery + full-screen viewer with swipe, zoom (double-click / pinch) and keyboard | Riad page |
| Real location: each riad has `lat`/`lng` → its own pin on the map | Home map, riad page, admin riad form |
| Weather for the riad's city (Open-Meteo, free, no API key) | Riad page |
| “Tourists who booked this riad also liked…” (co-booking query, best-rated fallback) | Riad page |
| Currency switcher MAD / ¥ CNY / € EUR / $ USD (remembered in the browser) | Header |
| Booking confirmation PDF + QR code; scanning the QR opens `/verify/<booking no>` | Booking page after payment |
| Reviews with up to 3 photos; owner replies (admin for riads, the guide for his own reviews) | Riad / guide pages, admin |
| Guide dashboard: own tours, earnings, chats, reviews | `/guide/` (log in as `lina`) |
| Photo manager: upload, delete, set cover | Admin → Riads → Edit |

### Key business rules
* Two stays overlap when `existing.check_in < new.check_out AND existing.check_out > new.check_in`.
  Back-to-back stays are allowed (check-in on the previous guest's check-out day).
* Only `pending` and `confirmed` bookings block a room or a guide. Cancelling frees the dates.
* Stays are at most 30 nights and can be booked at most 365 days ahead. Guests must not exceed room capacity.
* A guide takes one booking per day. The day rate covers 4 people, and each extra person adds 15%.
* Payment changes `pending → confirmed`. A cancelled paid booking is marked `refunded`.
* The PDF confirmation exists only after payment. Chat is open to the tourist, the guide and the admin only, and closes when the tour is cancelled.
* Tourists can cancel only before the start date.

## 5. Project structure

```
marhaba/
├── run.py                    # entry point (--setup-mysql, --seed, --debug); auto-upgrades old databases
├── .env                      # database connection settings
├── requirements.txt  Dockerfile  docker-compose.yml
├── marhaba/
│   ├── __init__.py           # app factory, CSRF, language, template helpers
│   ├── config.py             # settings (DATABASE_URL, SECRET_KEY, …)
│   ├── db.py                 # SQLite / MySQL adapter
│   ├── services.py           # ALL business logic (tested directly)
│   ├── auth.py               # module 1 routes + login_required / admin_required
│   ├── main.py               # tourist pages (modules 2–5)
│   ├── admin.py              # admin pages (modules 2–7), photo manager, notifications API
│   ├── guide.py              # guide dashboard
│   ├── pdfdoc.py             # booking PDF + QR code (ReportLab)
│   ├── media.py              # riad photos / hero slideshow
│   ├── upgrade.py            # v1/v2 → v3 database migration (keeps data)
│   ├── art.py                # SVG fallbacks (guide avatars, city art)
│   ├── i18n.py               # EN / FR / 中文 / العربية dictionary
│   ├── seed.py               # demo data
│   ├── sql/                  # schema_mysql.sql, schema_sqlite.sql, marhabadb_full.sql
│   ├── templates/            # Jinja2 pages (+ admin/, auth/, guide/)
│   └── static/               # css, js (main, premium, features, charts), img/photos
├── tools/build_full_dump.py  # rebuilds marhabadb_full.sql
└── tests/                    # pytest suites (147 tests)
```

## 6. Security measures
* Passwords hashed with Werkzeug (scrypt). Plain passwords are never stored.
* CSRF token on every POST form. Session cookie `HttpOnly` + `SameSite=Lax`.
* 100% parameterised SQL (no string-built user input) → no SQL injection.
* Jinja2 auto-escaping → no stored XSS from reviews or names.
* Ownership checks: a tourist can only see, pay or cancel their own bookings. `/admin/*` requires the admin role.
* Login redirect (`next=`) accepts only local paths, which blocks open redirects. Uploads are limited to image types and 4 MB.

## 7. Notes
* **ECharts offline:** the dashboard loads ECharts from `static/vendor/echarts.min.js` if you put the file there.
  Otherwise it tries Chinese CDNs (staticfile, bootcdn) and then international ones. With no internet, a built-in SVG
  renderer draws the same charts.
* All riads, guides, licence numbers and people in the demo data are **fictional**.
* The checkout is a **simulation** for teaching purposes. It is not connected to any real payment service.
* Prices are stored in Moroccan dirham (MAD). The currency switcher uses fixed demo rates (`CURRENCIES` in `config.py`).
* Map tiles, weather and ECharts need internet; without it the site shows built-in SVG fallbacks.
* Slideshow pictures: the JPG files in `marhaba/static/img/hero/`, shown in file-name order (use photos at least 1920 px wide).
  Current photos from Unsplash (Unsplash License): Alexander Psiuk, Pawel Franke, Milad Alizadeh, Chloé Lefleur,
  Kyriacos Georgiou, Miltiadis Fragkidis, Toa Heftiba, Pretty Pink, Marcel L.

## Forgot password — e-mail settings

The *Forgot password?* link on the log-in page asks for the account e-mail and sends a one-time
link (valid 30 minutes, max. 3 requests per hour; only a SHA-256 hash of the token is stored).

* **Demo mode (default):** `MAIL_SERVER` is empty in `.env`, so nothing is sent — the page shows
  the e-mail and the link instead. Good for presenting the project in class.
* **Real e-mails:** fill the `MAIL_*` lines in `.env` and restart `python run.py`.
  * Gmail: `MAIL_SERVER=smtp.gmail.com`, `MAIL_PORT=587`, `MAIL_USERNAME=you@gmail.com`,
    `MAIL_PASSWORD=` a 16-letter *App password* (Google account → Security → 2-Step Verification → App passwords).
  * QQ Mail (China): `MAIL_SERVER=smtp.qq.com`, `MAIL_PORT=465`, `MAIL_USE_SSL=1`,
    `MAIL_PASSWORD=` the 授权码 from QQ Mail settings (POP3/SMTP service).
