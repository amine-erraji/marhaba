-- Marhaba: Riad & Local Guide Booking Platform
-- MySQL 8.0 schema (utf8mb4 so Arabic and Chinese text are stored correctly)

SET FOREIGN_KEY_CHECKS = 0;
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
SET FOREIGN_KEY_CHECKS = 1;

CREATE TABLE users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(20)  NOT NULL UNIQUE,
    email         VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(80)  NOT NULL,
    phone         VARCHAR(30),
    nationality   VARCHAR(50),
    role          VARCHAR(10)  NOT NULL DEFAULT 'tourist',
    is_active     TINYINT(1)   NOT NULL DEFAULT 1,
    created_at    DATETIME     NOT NULL,
    CONSTRAINT chk_users_role CHECK (role IN ('tourist', 'admin', 'guide'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE cities (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    name_en     VARCHAR(60) NOT NULL UNIQUE,
    name_fr     VARCHAR(60) NOT NULL,
    name_zh     VARCHAR(60) NOT NULL,
    name_ar     VARCHAR(60) NOT NULL,
    region      VARCHAR(80) NOT NULL,
    theme       VARCHAR(20) NOT NULL DEFAULT 'blue',
    description TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE riads (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    city_id     INT          NOT NULL,
    name        VARCHAR(100) NOT NULL,
    address     VARCHAR(200) NOT NULL,
    description TEXT,
    amenities   VARCHAR(300),
    image       VARCHAR(200),
    stars       TINYINT      NOT NULL DEFAULT 3,
    lat         DECIMAL(9,6),
    lng         DECIMAL(9,6),
    is_active   TINYINT(1)   NOT NULL DEFAULT 1,
    created_at  DATETIME     NOT NULL,
    CONSTRAINT fk_riads_city FOREIGN KEY (city_id) REFERENCES cities(id),
    CONSTRAINT chk_riads_stars CHECK (stars BETWEEN 1 AND 5),
    INDEX idx_riads_city (city_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE rooms (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    riad_id         INT           NOT NULL,
    name            VARCHAR(80)   NOT NULL,
    room_type       VARCHAR(20)   NOT NULL,
    capacity        TINYINT       NOT NULL,
    price_per_night DECIMAL(10,2) NOT NULL,
    is_active       TINYINT(1)    NOT NULL DEFAULT 1,
    CONSTRAINT fk_rooms_riad FOREIGN KEY (riad_id) REFERENCES riads(id) ON DELETE CASCADE,
    CONSTRAINT chk_rooms_capacity CHECK (capacity BETWEEN 1 AND 10),
    CONSTRAINT chk_rooms_price CHECK (price_per_night > 0),
    INDEX idx_rooms_riad (riad_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE room_bookings (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    booking_no  VARCHAR(24)   NOT NULL UNIQUE,
    user_id     INT           NOT NULL,
    room_id     INT           NOT NULL,
    check_in    DATE          NOT NULL,
    check_out   DATE          NOT NULL,
    guests      TINYINT       NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    status      VARCHAR(12)   NOT NULL DEFAULT 'pending',
    created_at  DATETIME      NOT NULL,
    CONSTRAINT fk_rb_user FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT fk_rb_room FOREIGN KEY (room_id) REFERENCES rooms(id),
    CONSTRAINT chk_rb_dates CHECK (check_out > check_in),
    CONSTRAINT chk_rb_status CHECK (status IN ('pending','confirmed','completed','cancelled')),
    INDEX idx_rb_room_dates (room_id, check_in, check_out),
    INDEX idx_rb_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE guides (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    city_id       INT           NOT NULL,
    name          VARCHAR(80)   NOT NULL,
    license_no    VARCHAR(30)   NOT NULL UNIQUE,
    languages     VARCHAR(120)  NOT NULL,
    speciality    VARCHAR(120),
    bio           TEXT,
    photo         VARCHAR(200),
    price_per_day DECIMAL(10,2) NOT NULL,
    max_group     TINYINT       NOT NULL DEFAULT 8,
    is_active     TINYINT(1)    NOT NULL DEFAULT 1,
    user_id       INT           UNIQUE,
    CONSTRAINT fk_guides_city FOREIGN KEY (city_id) REFERENCES cities(id),
    CONSTRAINT fk_guides_user FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT chk_guides_price CHECK (price_per_day > 0),
    INDEX idx_guides_city (city_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE guide_bookings (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    booking_no  VARCHAR(24)   NOT NULL UNIQUE,
    user_id     INT           NOT NULL,
    guide_id    INT           NOT NULL,
    tour_date   DATE          NOT NULL,
    people      TINYINT       NOT NULL,
    total_price DECIMAL(10,2) NOT NULL,
    note        VARCHAR(300),
    status      VARCHAR(12)   NOT NULL DEFAULT 'pending',
    created_at  DATETIME      NOT NULL,
    CONSTRAINT fk_gb_user FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT fk_gb_guide FOREIGN KEY (guide_id) REFERENCES guides(id),
    CONSTRAINT chk_gb_status CHECK (status IN ('pending','confirmed','completed','cancelled')),
    INDEX idx_gb_guide_date (guide_id, tour_date),
    INDEX idx_gb_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE payments (
    id             INT AUTO_INCREMENT PRIMARY KEY,
    transaction_no VARCHAR(32)   NOT NULL UNIQUE,
    user_id        INT           NOT NULL,
    booking_type   VARCHAR(6)    NOT NULL,
    booking_id     INT           NOT NULL,
    method         VARCHAR(10)   NOT NULL,
    amount         DECIMAL(10,2) NOT NULL,
    status         VARCHAR(10)   NOT NULL DEFAULT 'paid',
    paid_at        DATETIME      NOT NULL,
    CONSTRAINT fk_pay_user FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT chk_pay_type CHECK (booking_type IN ('room','guide')),
    CONSTRAINT chk_pay_method CHECK (method IN ('alipay','wechat','unionpay','card')),
    CONSTRAINT chk_pay_status CHECK (status IN ('paid','refunded')),
    INDEX idx_pay_booking (booking_type, booking_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE reviews (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    user_id     INT          NOT NULL,
    target_type VARCHAR(6)   NOT NULL,
    target_id   INT          NOT NULL,
    rating      TINYINT      NOT NULL,
    comment     VARCHAR(500) NOT NULL,
    is_visible  TINYINT(1)   NOT NULL DEFAULT 1,
    created_at  DATETIME     NOT NULL,
    reply       VARCHAR(600),
    reply_by    INT,
    replied_at  DATETIME,
    CONSTRAINT fk_rev_reply_by FOREIGN KEY (reply_by) REFERENCES users(id),
    CONSTRAINT fk_rev_user FOREIGN KEY (user_id) REFERENCES users(id),
    CONSTRAINT chk_rev_type CHECK (target_type IN ('riad','guide')),
    CONSTRAINT chk_rev_rating CHECK (rating BETWEEN 1 AND 5),
    CONSTRAINT uq_rev_once UNIQUE (user_id, target_type, target_id),
    INDEX idx_rev_target (target_type, target_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE riad_photos (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    riad_id    INT          NOT NULL,
    path       VARCHAR(200) NOT NULL,
    caption    VARCHAR(120),
    sort_order INT          NOT NULL DEFAULT 0,
    created_at DATETIME     NOT NULL,
    CONSTRAINT fk_rp_riad FOREIGN KEY (riad_id) REFERENCES riads(id) ON DELETE CASCADE,
    INDEX idx_rp_riad (riad_id, sort_order)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE messages (
    id               INT AUTO_INCREMENT PRIMARY KEY,
    guide_booking_id INT           NOT NULL,
    sender_id        INT           NOT NULL,
    body             VARCHAR(1000) NOT NULL,
    is_read          TINYINT(1)    NOT NULL DEFAULT 0,
    created_at       DATETIME      NOT NULL,
    CONSTRAINT fk_msg_booking FOREIGN KEY (guide_booking_id) REFERENCES guide_bookings(id) ON DELETE CASCADE,
    CONSTRAINT fk_msg_sender FOREIGN KEY (sender_id) REFERENCES users(id),
    INDEX idx_msg_booking (guide_booking_id, id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE review_photos (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    review_id  INT          NOT NULL,
    path       VARCHAR(200) NOT NULL,
    created_at DATETIME     NOT NULL,
    CONSTRAINT fk_rph_review FOREIGN KEY (review_id) REFERENCES reviews(id) ON DELETE CASCADE,
    INDEX idx_rph_review (review_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE password_resets (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT          NOT NULL,
    token_hash CHAR(64)     NOT NULL UNIQUE,
    expires_at DATETIME     NOT NULL,
    used_at    DATETIME,
    created_at DATETIME     NOT NULL,
    CONSTRAINT fk_pr_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_pr_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
