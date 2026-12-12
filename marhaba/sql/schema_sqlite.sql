-- Marhaba: SQLite version of the schema (used for quick local runs and unit tests).
-- Same tables and constraints as schema_mysql.sql.

PRAGMA foreign_keys = OFF;
DROP TABLE IF EXISTS password_resets;
DROP TABLE IF EXISTS review_photos;
DROP TABLE IF EXISTS messages;
DROP TABLE IF EXISTS riad_photos;
DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS payments;
DROP TABLE IF EXISTS guide_bookings;
DROP TABLE IF EXISTS room_bookings;
DROP TABLE IF EXISTS guides;
DROP TABLE IF EXISTS rooms;
DROP TABLE IF EXISTS riads;
DROP TABLE IF EXISTS cities;
DROP TABLE IF EXISTS users;
PRAGMA foreign_keys = ON;

CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      VARCHAR(20)  NOT NULL UNIQUE,
    email         VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(80)  NOT NULL,
    phone         VARCHAR(30),
    nationality   VARCHAR(50),
    role          VARCHAR(10)  NOT NULL DEFAULT 'tourist' CHECK (role IN ('tourist','admin','guide')),
    is_active     INTEGER      NOT NULL DEFAULT 1,
    created_at    TEXT         NOT NULL
);

CREATE TABLE cities (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name_en     VARCHAR(60) NOT NULL UNIQUE,
    name_fr     VARCHAR(60) NOT NULL,
    name_zh     VARCHAR(60) NOT NULL,
    name_ar     VARCHAR(60) NOT NULL,
    region      VARCHAR(80) NOT NULL,
    theme       VARCHAR(20) NOT NULL DEFAULT 'blue',
    description TEXT
);

CREATE TABLE riads (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    city_id     INTEGER      NOT NULL REFERENCES cities(id),
    name        VARCHAR(100) NOT NULL,
    address     VARCHAR(200) NOT NULL,
    description TEXT,
    amenities   VARCHAR(300),
    image       VARCHAR(200),
    stars       INTEGER      NOT NULL DEFAULT 3 CHECK (stars BETWEEN 1 AND 5),
    lat         REAL,
    lng         REAL,
    is_active   INTEGER      NOT NULL DEFAULT 1,
    created_at  TEXT         NOT NULL
);
CREATE INDEX idx_riads_city ON riads(city_id);

CREATE TABLE rooms (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    riad_id         INTEGER     NOT NULL REFERENCES riads(id) ON DELETE CASCADE,
    name            VARCHAR(80) NOT NULL,
    room_type       VARCHAR(20) NOT NULL,
    capacity        INTEGER     NOT NULL CHECK (capacity BETWEEN 1 AND 10),
    price_per_night REAL        NOT NULL CHECK (price_per_night > 0),
    is_active       INTEGER     NOT NULL DEFAULT 1
);
CREATE INDEX idx_rooms_riad ON rooms(riad_id);

CREATE TABLE room_bookings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_no  VARCHAR(24) NOT NULL UNIQUE,
    user_id     INTEGER     NOT NULL REFERENCES users(id),
    room_id     INTEGER     NOT NULL REFERENCES rooms(id),
    check_in    TEXT        NOT NULL,
    check_out   TEXT        NOT NULL,
    guests      INTEGER     NOT NULL,
    total_price REAL        NOT NULL,
    status      VARCHAR(12) NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','confirmed','completed','cancelled')),
    created_at  TEXT        NOT NULL,
    CHECK (check_out > check_in)
);
CREATE INDEX idx_rb_room_dates ON room_bookings(room_id, check_in, check_out);
CREATE INDEX idx_rb_user ON room_bookings(user_id);

CREATE TABLE guides (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    city_id       INTEGER      NOT NULL REFERENCES cities(id),
    name          VARCHAR(80)  NOT NULL,
    license_no    VARCHAR(30)  NOT NULL UNIQUE,
    languages     VARCHAR(120) NOT NULL,
    speciality    VARCHAR(120),
    bio           TEXT,
    photo         VARCHAR(200),
    price_per_day REAL         NOT NULL CHECK (price_per_day > 0),
    max_group     INTEGER      NOT NULL DEFAULT 8,
    is_active     INTEGER      NOT NULL DEFAULT 1,
    user_id       INTEGER      UNIQUE REFERENCES users(id)
);
CREATE INDEX idx_guides_city ON guides(city_id);

CREATE TABLE guide_bookings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_no  VARCHAR(24) NOT NULL UNIQUE,
    user_id     INTEGER     NOT NULL REFERENCES users(id),
    guide_id    INTEGER     NOT NULL REFERENCES guides(id),
    tour_date   TEXT        NOT NULL,
    people      INTEGER     NOT NULL,
    total_price REAL        NOT NULL,
    note        VARCHAR(300),
    status      VARCHAR(12) NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending','confirmed','completed','cancelled')),
    created_at  TEXT        NOT NULL
);
CREATE INDEX idx_gb_guide_date ON guide_bookings(guide_id, tour_date);
CREATE INDEX idx_gb_user ON guide_bookings(user_id);

CREATE TABLE payments (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_no VARCHAR(32) NOT NULL UNIQUE,
    user_id        INTEGER     NOT NULL REFERENCES users(id),
    booking_type   VARCHAR(6)  NOT NULL CHECK (booking_type IN ('room','guide')),
    booking_id     INTEGER     NOT NULL,
    method         VARCHAR(10) NOT NULL CHECK (method IN ('alipay','wechat','unionpay','card')),
    amount         REAL        NOT NULL,
    status         VARCHAR(10) NOT NULL DEFAULT 'paid' CHECK (status IN ('paid','refunded')),
    paid_at        TEXT        NOT NULL
);
CREATE INDEX idx_pay_booking ON payments(booking_type, booking_id);

CREATE TABLE reviews (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER      NOT NULL REFERENCES users(id),
    target_type VARCHAR(6)   NOT NULL CHECK (target_type IN ('riad','guide')),
    target_id   INTEGER      NOT NULL,
    rating      INTEGER      NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     VARCHAR(500) NOT NULL,
    is_visible  INTEGER      NOT NULL DEFAULT 1,
    created_at  TEXT         NOT NULL,
    reply       VARCHAR(600),
    reply_by    INTEGER REFERENCES users(id),
    replied_at  TEXT,
    UNIQUE (user_id, target_type, target_id)
);
CREATE INDEX idx_rev_target ON reviews(target_type, target_id);

CREATE TABLE riad_photos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    riad_id    INTEGER      NOT NULL REFERENCES riads(id) ON DELETE CASCADE,
    path       VARCHAR(200) NOT NULL,
    caption    VARCHAR(120),
    sort_order INTEGER      NOT NULL DEFAULT 0,
    created_at TEXT         NOT NULL
);
CREATE INDEX idx_rp_riad ON riad_photos(riad_id, sort_order);

CREATE TABLE messages (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    guide_booking_id INTEGER       NOT NULL REFERENCES guide_bookings(id) ON DELETE CASCADE,
    sender_id        INTEGER       NOT NULL REFERENCES users(id),
    body             VARCHAR(1000) NOT NULL,
    is_read          INTEGER       NOT NULL DEFAULT 0,
    created_at       TEXT          NOT NULL
);
CREATE INDEX idx_msg_booking ON messages(guide_booking_id, id);

CREATE TABLE review_photos (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    review_id  INTEGER      NOT NULL REFERENCES reviews(id) ON DELETE CASCADE,
    path       VARCHAR(200) NOT NULL,
    created_at TEXT         NOT NULL
);
CREATE INDEX idx_rph_review ON review_photos(review_id);

CREATE TABLE password_resets (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER  NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash CHAR(64) NOT NULL UNIQUE,
    expires_at TEXT     NOT NULL,
    used_at    TEXT,
    created_at TEXT     NOT NULL
);
CREATE INDEX idx_pr_user ON password_resets(user_id);
