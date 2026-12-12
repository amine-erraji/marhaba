-- Marhaba: Riad & Local Guide Booking Platform — complete database (version 3)
-- Schema + data. Import in MySQL Workbench: Server > Data Import > Import from Self-Contained File,
-- or: mysql -u root -p < marhabadb_full.sql
-- Works on MySQL 8.0+ and MariaDB 10.4+ (XAMPP).

CREATE DATABASE IF NOT EXISTS marhabadb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE marhabadb;
SET NAMES utf8mb4;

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

-- ------------------------------------------------------------- data
SET FOREIGN_KEY_CHECKS = 0;

-- users (26 rows)
INSERT INTO users (id,username,email,password_hash,full_name,phone,nationality,role,is_active,created_at) VALUES
(1,'admin','admin@marhaba.ma','scrypt:32768:8:1$JL4qQDuipKdMkAVN$88e532718f33062f78fea718d3b5423dc11909679fd18dbc5fbe0117071745a17b8d715eaf743d74513b67d7fad9b4b8af2dd5d67d4013c0deebcc47bf2b80b8','Platform Administrator','+212 600 000 000','Morocco','admin',1,'2026-04-24 23:29:55'),
(2,'tourist','tourist@example.com','scrypt:32768:8:1$1g9Ia5EWF4oRyyiT$06456e990c4f8877c57896f7825f3cfb13719837902810a3db0a9075befdf17f9b4af20b136a4d9c9bd2c5a7fdf26d590ff4a4192c15a55c6ed8a82ce95cd1ac','Demo Tourist','+86 138 0000 0000','China','tourist',1,'2026-05-04 19:29:55'),
(3,'lihua','lihua@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Li Hua','','China','tourist',1,'2026-05-14 16:29:55'),
(4,'wangwei','wangwei@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Wang Wei','','China','tourist',1,'2026-05-26 16:29:55'),
(5,'zhangmin','zhangmin@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Zhang Min','','China','tourist',1,'2026-06-07 14:29:55'),
(6,'sophie','sophie@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Sophie Martin','','France','tourist',1,'2026-06-19 23:29:55'),
(7,'lucas','lucas@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Lucas Bernard','','France','tourist',1,'2026-07-01 21:29:55'),
(8,'john','john@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','John Carter','','United Kingdom','tourist',1,'2026-07-13 15:29:55'),
(9,'carlos','carlos@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Carlos Ruiz','','Spain','tourist',1,'2026-07-25 15:29:55'),
(10,'fatima','fatima@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Fatima Zahra Idrissi','','Morocco','tourist',1,'2026-08-06 16:29:55'),
(11,'emma','emma@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Emma Schneider','','Germany','tourist',1,'2026-08-18 18:29:55'),
(12,'yuki','yuki@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Yuki Tanaka','','Japan','tourist',1,'2026-08-30 15:29:55'),
(13,'chenjie','chenjie@example.com','scrypt:32768:8:1$UW6HKlOvsKq63cPb$87736d27c3528270406549c6c9c288aca0ff928841022bfa0829421a5d0c0b4e9d0035a6ebe0177f68f68e87fd487dcfc0e7bb363919eacc6271c0fe19ebca03','Chen Jie','','China','tourist',1,'2026-09-11 16:29:55'),
(14,'Amine','amine@amine.com','scrypt:32768:8:1$uHIlSP4mnX6PGMPZ$de4128b2039b2d7d9a3ef1ef722919eb8f70bb0fc64735368463a8b1abd7e1673def85b3cdd50248e384c86bf429ffb936623d3184acacb1d3d764e4d8b80542','Amine','08998098099087890','Spain','tourist',1,'2026-11-11 00:31:29'),
(15,'Amine1','amine1@amine.com','scrypt:32768:8:1$yvlsmbcsBAWXAREX$47ad243e259ac2c0623361624645f1c4a95e3c2365b76056fb3cda7513832e489aba25fcd614af1b200f23b034305ce05da64844bbed14bf50b061888aeb2ed4','Amine','060000000','United Kingdom','tourist',1,'2026-11-11 00:35:57'),
(16,'Yassine','yassine@marhaba.com','scrypt:32768:8:1$FHkXsDCby06lp35O$d54a8dc6994dbc2d90ccb1fe1e316cdf8a1f0226a0198f8ed56ae38ede4c00e7bdaeb21d3cf99d11ae9c44ba9bfcd995ad1a52a8e2b1ddae5570d790d520bddb','Yassine','4567890987890','United Kingdom','tourist',1,'2026-11-23 03:12:08'),
(17,'youssef','youssef@guides.marhaba.ma','scrypt:32768:8:1$cq4IMRKYryVVwD4r$bf3e8f7791b8d5efabff00d4a696be209c77d1e650f525282b4904f8522782af09744c7cf88b5238cd9272edf331680322698d71d5122c39297aa2139ee5288d','Youssef El Amrani','','Morocco','guide',1,'2026-11-27 22:04:06'),
(18,'salma','salma@guides.marhaba.ma','scrypt:32768:8:1$i4vk6TKOxLjBcqW0$c98ee09fe41c3866548d7597644405610b2d7c98b8c24be6d2cfd307606e5d1cca551406850f13c17ce0841441467aaaff328c2e59707353d76c0724a1de55e3','Salma Bennani','','Morocco','guide',1,'2026-11-27 22:04:06'),
(19,'hassan','hassan@guides.marhaba.ma','scrypt:32768:8:1$4JLjG151h98BrAKS$ea0856f6f794c009d3caa010af25f69bf0d86118c500ec661f7cfd74f30e8972135e3221616ce842636dde9a71a36aa3d5c7840df7df11850bdbc9475bd6d9d3','Hassan Ouzzine','','Morocco','guide',1,'2026-11-27 22:04:06'),
(20,'lina','lina@guides.marhaba.ma','scrypt:32768:8:1$ZP43VLzSjWTNW6gu$80d46f93e0c3d81092e8ab2f4f71d5103db2e8f0d93115310929441242aa6e6bac6fc8bab85a8eeef94cabf25a0c49a929e97181d43dc9360cd1cb5bb7a6efda','Li Na (李娜)','','Morocco','guide',1,'2026-11-27 22:04:06'),
(21,'omar','omar@guides.marhaba.ma','scrypt:32768:8:1$7PUT20sMBGRyzZ2G$bb17c4f70d7b2995460eea39ebb243987e404aed8212e01bc8769a6255f7bf9f3c96229bc414d870ce6068724996fb17e7e954ab30a9a273bb8b421b850c2a70','Omar Aït Lahcen','','Morocco','guide',1,'2026-11-27 22:04:06'),
(22,'nadia','nadia@guides.marhaba.ma','scrypt:32768:8:1$gBje2msmNwt1QH1E$3c67ef2e45ed64cf8f960f97ee8d34c9644815f1f7f355b54e12b90087197ebcb66c911fcfb3ff61d59ddd719141c0d75ab5ff3d41930e08d2d790df3ead2bd6','Nadia Tazi','','Morocco','guide',1,'2026-11-27 22:04:06'),
(23,'karim','karim@guides.marhaba.ma','scrypt:32768:8:1$98DZRSOIiQEjHSfz$4458d34ea44265125b936ce41e9084202acd9cea573cc2e3ac936e5ff0b2fc8ab8db9e4003cef26da75873f8326705e1f9458500b81230085b3975ba99118dd6','Karim Alaoui','','Morocco','guide',1,'2026-11-27 22:04:06'),
(24,'rachid','rachid@guides.marhaba.ma','scrypt:32768:8:1$8jSkEZy1Mfow3LUc$7fb570c6682f4a9fdae4fe901d10de1732beca7279fbebcdcb07a127b20da5a7591c6ce8dfdfa4b38c0419aeb436acf47cd2205dec219ac76f753d8cfdf6c456','Rachid Gnaoui','','Morocco','guide',1,'2026-11-27 22:04:06'),
(25,'moha','moha@guides.marhaba.ma','scrypt:32768:8:1$PIxd7H70upTLIN1N$2b30d98db813b59f5b84f1ada09cf1ca3aef71555ad0cccc94e39327a19167baaabba71d697551b7f89bfd4b7d4852b93ffc50c914338666e467c55a293d4fad','Moha Ouhmad','','Morocco','guide',1,'2026-11-27 22:04:06'),
(26,'imane','imane@guides.marhaba.ma','scrypt:32768:8:1$XkBBFpzMq469Ry7N$2fff6766227e72fb840bff1e678cd4b468fefacf6652d4a1c472338560d18afcac96d427c60baf34ce16aaf3314c895e522bbdfb3d086a1aad65226e2dcb8bbd','Imane Fassi','','Morocco','guide',1,'2026-11-27 22:04:06');

-- cities (6 rows)
INSERT INTO cities (id,name_en,name_fr,name_zh,name_ar,region,theme,description) VALUES
(1,'Chefchaouen','Chefchaouen','舍夫沙万','شفشاون','Tanger-Tétouan-Al Hoceïma','blue','The blue pearl of the Rif mountains: blue-washed alleys, mountain springs and a calm medina.'),
(2,'Marrakech','Marrakech','马拉喀什','مراكش','Marrakech-Safi','terracotta','The red city: Jemaa el-Fna square, souks, gardens and the Atlas mountains on the horizon.'),
(3,'Fès','Fès','非斯','فاس','Fès-Meknès','green','Home of Fès el-Bali, one of the largest car-free medinas in the world, and its leather tanneries.'),
(4,'Essaouira','Essaouira','索维拉','الصويرة','Marrakech-Safi','teal','A windy Atlantic port with white-and-blue houses, ramparts, fresh fish and Gnaoua music.'),
(5,'Merzouga','Merzouga','梅尔祖卡','مرزوكة','Drâa-Tafilalet','sand','Gateway to the Erg Chebbi dunes: camel treks, desert camps and starry nights.'),
(6,'Rabat','Rabat','拉巴特','الرباط','Rabat-Salé-Kénitra','blue','The calm capital by the ocean, with the Kasbah of the Udayas and the Hassan Tower.');

-- riads (13 rows)
INSERT INTO riads (id,city_id,name,address,description,amenities,image,stars,lat,lng,is_active,created_at) VALUES
(1,1,'Dar Azraq','Derb Souika 12, Medina, Chefchaouen','A blue-washed family house with a rooftop terrace facing the Rif mountains. Breakfast with fresh msemen and local honey.','Rooftop terrace, Mountain view, Breakfast, Wi-Fi',NULL,4,35.1688,-5.2636,1,'2026-04-04 17:29:55'),
(2,1,'Riad Ras El Ma','Rue Ras El Ma 4, Chefchaouen','Five minutes from the Ras El Ma spring, a quiet riad with a tiled courtyard and orange tree.','Courtyard, Breakfast, Wi-Fi, Near the waterfall',NULL,3,35.1716,-5.2585,1,'2026-04-04 15:29:55'),
(3,2,'Riad Yasmine Rouge','Derb Arset Aouzal 21, Medina, Marrakech','A five-star riad around a green-tiled plunge pool, ten minutes\' walk from Jemaa el-Fna. Private hammam on request.','Plunge pool, Hammam, Rooftop, Airport transfer',NULL,5,31.6295,-7.989,1,'2026-04-04 17:29:55'),
(4,2,'Dar Koutoubia','Derb Sidi Bouloukat 7, Marrakech','Traditional house with carved cedar ceilings and a cooking class to learn tagine and couscous.','Courtyard, Breakfast, Cooking class, Wi-Fi',NULL,4,31.6258,-7.993,1,'2026-04-04 21:29:55'),
(5,2,'Riad Palmeraie','Route de Fès km 6, Palmeraie, Marrakech','A garden riad among palm trees outside the medina, quiet and ideal for families.','Garden, Pool, Parking, Breakfast',NULL,4,31.668,-7.96,1,'2026-04-05 00:29:55'),
(6,3,'Dar Fassia','Derb Bennis 3, Fès el-Bali','A 19th-century palace with original zellige mosaics and a rooftop overlooking the tanneries.','Zellige courtyard, Hammam, Rooftop, Breakfast',NULL,5,34.064,-4.977,1,'2026-04-04 15:29:55'),
(7,3,'Riad Karaouiyine','Derb Lamtiyine 18, Fès','Simple and warm, steps from the Al Quaraouiyine mosque and the copper souk.','Courtyard, Breakfast, Wi-Fi',NULL,3,34.0647,-4.9733,1,'2026-04-04 23:29:55'),
(8,4,'Dar Mogador','Rue Ibn Rochd 9, Medina, Essaouira','White-and-blue riad by the ramparts with ocean views and grilled sardines at the port nearby.','Sea view, Rooftop, Breakfast, Wi-Fi',NULL,4,31.5125,-9.77,1,'2026-04-04 23:29:55'),
(9,4,'Riad Alizé','Derb Laalouj 15, Essaouira','Named after the trade winds, a relaxed riad popular with surfers and musicians.','Terrace, Breakfast, Surf storage',NULL,3,31.514,-9.768,1,'2026-04-04 20:29:55'),
(10,5,'Kasbah Erg Chebbi','Hassi Labied, Merzouga','An adobe kasbah at the foot of the dunes. Sunset camel trek and Berber dinner included.','Desert view, Pool, Camel trek, Dinner',NULL,4,31.145,-4.02,1,'2026-04-04 23:29:55'),
(11,5,'Desert Star Camp','Erg Chebbi, Merzouga','Comfortable tents in the middle of the dunes, with drums around the fire and a sky full of stars.','Luxury tents, Dinner, Stargazing',NULL,3,31.12,-3.98,1,'2026-04-04 17:29:55'),
(12,6,'Riad Oudaya','Rue Jamaa 22, Kasbah des Oudayas, Rabat','Inside the blue-and-white Kasbah of the Udayas, with a terrace above the Bouregreg river mouth.','Ocean view, Breakfast, Wi-Fi',NULL,4,34.031,-6.836,1,'2026-04-05 00:29:55'),
(13,3,'Riad Oujda','ewfwefwefwef','wefwefwef','wefwefwefwef',NULL,3,34.032000000000004,-5.0,1,'2026-11-23 03:14:21');

-- rooms (32 rows)
INSERT INTO rooms (id,riad_id,name,room_type,capacity,price_per_night,is_active) VALUES
(1,1,'Rif View Room','double',2,620.0,1),
(2,1,'Indigo Suite','suite',3,980.0,1),
(3,1,'Little Blue Room','single',1,390.0,1),
(4,2,'Orange Tree Room','double',2,480.0,1),
(5,2,'Family Room','family',4,820.0,1),
(6,3,'Jasmine Suite','suite',3,2400.0,1),
(7,3,'Majorelle Room','double',2,1450.0,1),
(8,3,'Atlas Twin','twin',2,1300.0,1),
(9,4,'Cedar Room','double',2,950.0,1),
(10,4,'Spice Family Room','family',5,1650.0,1),
(11,4,'Saffron Single','single',1,600.0,1),
(12,5,'Garden Room','double',2,1100.0,1),
(13,5,'Palm Family Suite','family',4,1900.0,1),
(14,6,'Royal Suite','suite',3,2100.0,1),
(15,6,'Zellige Room','double',2,1200.0,1),
(16,6,'Andalous Twin','twin',2,1150.0,1),
(17,7,'Scholar Room','double',2,520.0,1),
(18,7,'Courtyard Family','family',4,880.0,1),
(19,7,'Student Single','single',1,330.0,1),
(20,8,'Ocean Room','double',2,780.0,1),
(21,8,'Gnaoua Suite','suite',3,1250.0,1),
(22,9,'Wind Room','double',2,560.0,1),
(23,9,'Surf Twin','twin',2,540.0,1),
(24,9,'Family Loft','family',4,900.0,1),
(25,10,'Dune View Room','double',2,900.0,1),
(26,10,'Nomad Family Room','family',5,1500.0,1),
(27,11,'Star Tent','double',2,1050.0,1),
(28,11,'Caravan Tent','family',4,1700.0,1),
(29,12,'Bouregreg Room','double',2,850.0,1),
(30,12,'Kasbah Suite','suite',3,1300.0,1),
(31,12,'Andalusian Single','single',1,520.0,1),
(32,13,'qwdqwd','single',2,8881.0,1);

-- room_bookings (74 rows)
INSERT INTO room_bookings (id,booking_no,user_id,room_id,check_in,check_out,guests,total_price,status,created_at) VALUES
(1,'RB260708000054',12,27,'2026-08-01','2026-08-03',2,2100.0,'completed','2026-07-08 20:29:55'),
(2,'RB260626000192',10,3,'2026-07-18','2026-07-21',1,1170.0,'completed','2026-06-26 22:29:55'),
(3,'RB260715000280',7,12,'2026-08-15','2026-08-16',2,1100.0,'completed','2026-07-15 15:29:55'),
(4,'RB260905000376',10,30,'2026-10-05','2026-10-10',1,6500.0,'completed','2026-09-05 16:29:55'),
(5,'RB260630000464',13,31,'2026-08-15','2026-08-16',1,520.0,'cancelled','2026-06-30 15:29:55'),
(6,'RB260913000579',9,5,'2026-09-24','2026-09-28',3,3280.0,'cancelled','2026-09-13 17:29:55'),
(7,'RB260824000661',8,18,'2026-10-02','2026-10-07',4,4400.0,'cancelled','2026-08-24 17:29:55'),
(8,'RB260903000786',6,7,'2026-09-07','2026-09-08',2,1450.0,'completed','2026-09-03 14:29:55'),
(9,'RB260905000865',5,30,'2026-10-10','2026-10-14',3,5200.0,'completed','2026-09-05 17:29:55'),
(10,'RB260821000943',6,27,'2026-09-23','2026-09-24',2,1050.0,'completed','2026-08-21 16:29:55'),
(11,'RB260711001022',13,27,'2026-07-19','2026-07-22',1,3150.0,'completed','2026-07-11 19:29:55'),
(12,'RB261107001179',9,5,'2026-11-16','2026-11-17',1,820.0,'confirmed','2026-11-07 15:29:55'),
(13,'RB260908001244',5,26,'2026-09-19','2026-09-24',3,7500.0,'completed','2026-09-08 16:29:55'),
(14,'RB260712001347',5,18,'2026-08-22','2026-08-24',1,1760.0,'completed','2026-07-12 16:29:55'),
(15,'RB260728001458',10,10,'2026-08-25','2026-08-27',1,3300.0,'completed','2026-07-28 21:29:55'),
(16,'RB260529001570',7,27,'2026-06-24','2026-06-25',2,1050.0,'completed','2026-05-29 16:29:55'),
(17,'RB260617001676',9,16,'2026-07-30','2026-08-01',1,2300.0,'completed','2026-06-17 15:29:55'),
(18,'RB261024001792',12,8,'2026-12-02','2026-12-06',1,5200.0,'confirmed','2026-10-24 21:29:55'),
(19,'RB261029001812',10,21,'2026-11-30','2026-12-02',1,2500.0,'confirmed','2026-10-29 14:29:55'),
(20,'RB260701001959',5,17,'2026-07-13','2026-07-15',2,1040.0,'cancelled','2026-07-01 22:29:55'),
(21,'RB260727002054',10,14,'2026-08-05','2026-08-09',1,8400.0,'completed','2026-07-27 22:29:55'),
(22,'RB260819002177',4,15,'2026-09-25','2026-09-29',2,4800.0,'completed','2026-08-19 23:29:55'),
(23,'RB260717002295',3,1,'2026-08-31','2026-09-03',1,1860.0,'completed','2026-07-17 16:29:55'),
(24,'RB260617002345',12,18,'2026-07-25','2026-07-27',2,1760.0,'completed','2026-06-17 15:29:55'),
(25,'RB261016002423',4,18,'2026-11-05','2026-11-06',1,880.0,'completed','2026-10-16 22:29:55'),
(26,'RB260704002547',3,21,'2026-07-28','2026-07-31',2,3750.0,'completed','2026-07-04 23:29:55'),
(27,'RB260727002612',6,14,'2026-07-31','2026-08-01',2,2100.0,'completed','2026-07-27 21:29:55'),
(28,'RB260608002750',9,25,'2026-07-22','2026-07-27',1,4500.0,'completed','2026-06-08 18:29:55'),
(29,'RB260908002865',10,12,'2026-10-05','2026-10-08',1,3300.0,'completed','2026-09-08 00:29:55'),
(30,'RB260821002935',8,10,'2026-10-01','2026-10-02',5,1650.0,'completed','2026-08-21 19:29:55'),
(31,'RB261011003086',3,20,'2026-10-17','2026-10-19',2,1560.0,'completed','2026-10-11 19:29:55'),
(32,'RB261009003140',11,14,'2026-11-04','2026-11-08',2,8400.0,'completed','2026-10-09 18:29:55'),
(33,'RB260525003228',2,18,'2026-07-02','2026-07-07',2,4400.0,'completed','2026-05-25 20:29:55'),
(34,'RB261006003380',7,9,'2026-11-19','2026-11-24',1,4750.0,'confirmed','2026-10-06 22:29:55'),
(35,'RB260904003417',10,28,'2026-09-29','2026-10-04',1,8500.0,'cancelled','2026-09-04 19:29:55'),
(36,'RB260713003529',5,21,'2026-07-20','2026-07-22',3,2500.0,'cancelled','2026-07-13 16:29:55'),
(37,'RB260810003635',8,29,'2026-08-28','2026-09-02',2,4250.0,'completed','2026-08-10 19:29:55'),
(38,'RB260615003762',9,26,'2026-07-08','2026-07-10',2,3000.0,'completed','2026-06-15 14:29:55'),
(39,'RB260812003832',2,29,'2026-09-18','2026-09-22',1,3400.0,'completed','2026-08-12 14:29:55'),
(40,'RB261016003949',13,23,'2026-10-21','2026-10-26',1,2700.0,'completed','2026-10-16 15:29:55'),
(41,'RB261005004049',3,4,'2026-11-02','2026-11-05',1,1440.0,'completed','2026-10-05 20:29:55'),
(42,'RB260827004159',6,29,'2026-10-04','2026-10-07',1,2550.0,'completed','2026-08-27 22:29:55'),
(43,'RB260928004279',10,12,'2026-11-04','2026-11-05',1,1100.0,'completed','2026-09-28 19:29:55'),
(44,'RB260702004357',3,1,'2026-08-17','2026-08-18',2,620.0,'completed','2026-07-02 23:29:55'),
(45,'RB260610004451',4,18,'2026-07-23','2026-07-25',4,1760.0,'completed','2026-06-10 23:29:55'),
(46,'RB261023004592',13,28,'2026-11-20','2026-11-23',1,5100.0,'pending','2026-10-23 20:29:55'),
(47,'RB260706004655',9,12,'2026-07-17','2026-07-22',2,5500.0,'completed','2026-07-06 21:29:55'),
(48,'RB260823004765',9,26,'2026-09-12','2026-09-14',5,3000.0,'completed','2026-08-23 19:29:55'),
(49,'RB260526004835',7,11,'2026-06-30','2026-07-04',1,2400.0,'completed','2026-05-26 22:29:55'),
(50,'RB260813004929',7,30,'2026-09-12','2026-09-17',2,6500.0,'completed','2026-08-13 21:29:55');
INSERT INTO room_bookings (id,booking_no,user_id,room_id,check_in,check_out,guests,total_price,status,created_at) VALUES
(51,'RB261011005028',7,9,'2026-11-04','2026-11-07',2,2850.0,'completed','2026-10-11 20:29:55'),
(52,'RB260903005161',3,25,'2026-09-25','2026-09-30',2,4500.0,'completed','2026-09-03 14:29:55'),
(53,'RB261017005264',7,14,'2026-11-21','2026-11-26',2,10500.0,'pending','2026-10-17 21:29:55'),
(54,'RB261026005381',7,21,'2026-11-24','2026-11-26',3,2500.0,'confirmed','2026-10-26 20:29:55'),
(55,'RB260615005471',7,5,'2026-07-30','2026-08-04',3,4100.0,'completed','2026-06-15 17:29:55'),
(56,'RB260903005575',12,4,'2026-09-27','2026-09-28',2,480.0,'completed','2026-09-03 17:29:55'),
(57,'RB260626005638',5,23,'2026-06-30','2026-07-01',2,540.0,'completed','2026-06-26 19:29:55'),
(58,'RB260727005723',11,3,'2026-09-02','2026-09-07',1,1950.0,'completed','2026-07-27 22:29:55'),
(59,'RB260623005894',4,2,'2026-07-29','2026-07-31',2,1960.0,'completed','2026-06-23 14:29:55'),
(60,'RB260908005971',7,16,'2026-09-13','2026-09-17',2,4600.0,'completed','2026-09-08 00:29:55'),
(61,'RB260808006048',5,15,'2026-08-29','2026-09-03',1,6000.0,'cancelled','2026-08-08 18:29:55'),
(62,'RB260728006148',2,19,'2026-08-05','2026-08-10',1,1650.0,'cancelled','2026-07-28 16:29:55'),
(63,'RB260703006250',3,20,'2026-08-09','2026-08-14',2,3900.0,'completed','2026-07-03 17:29:55'),
(64,'RB260620006359',3,6,'2026-07-05','2026-07-08',3,7200.0,'completed','2026-06-20 16:29:55'),
(65,'RB260715006477',2,7,'2026-08-03','2026-08-05',1,2900.0,'completed','2026-07-15 16:29:55'),
(66,'RB260819006579',10,5,'2026-09-15','2026-09-19',2,3280.0,'completed','2026-08-19 15:29:55'),
(67,'RB260617006632',12,5,'2026-06-24','2026-06-25',2,820.0,'completed','2026-06-17 20:29:55'),
(68,'RB260811006798',10,31,'2026-08-23','2026-08-27',1,2080.0,'completed','2026-08-11 22:29:55'),
(69,'RB261002006813',12,6,'2026-11-01','2026-11-06',2,12000.0,'completed','2026-10-02 16:29:55'),
(70,'RB260729006915',13,22,'2026-08-11','2026-08-14',2,1680.0,'completed','2026-07-29 16:29:55'),
(71,'RB26111100295643830',2,1,'2026-10-30','2026-11-02',2,1860.0,'completed','2026-10-09 23:29:55'),
(72,'RB261111002956086015',2,16,'2026-12-06','2026-12-08',2,2300.0,'confirmed','2026-11-09 17:29:55'),
(73,'RB261111002956596019',2,20,'2026-12-21','2026-12-23',2,1560.0,'pending','2026-11-09 16:29:55'),
(74,'RB2611230316524367',16,14,'2026-12-12','2026-12-23',2,23100.0,'confirmed','2026-11-23 03:16:52');

-- guides (10 rows)
INSERT INTO guides (id,city_id,name,license_no,languages,speciality,bio,photo,price_per_day,max_group,is_active,user_id) VALUES
(1,1,'Youssef El Amrani','MA-GT-2017-0112','Arabic, Darija, Spanish, English','Rif mountain hikes & Akchour waterfalls','Born in Chefchaouen, Youssef has guided hikers in Talassemtane National Park for nine years.',NULL,450.0,8,1,17),
(2,1,'Salma Bennani','MA-GT-2020-0318','Arabic, Darija, French, Chinese','Medina photography walks','Salma studied Chinese in Tangier and loves showing visitors the best photo spots in the blue city.',NULL,500.0,6,1,18),
(3,2,'Hassan Ouzzine','MA-GT-2012-0045','Arabic, Tamazight, French, English','Souks, crafts & food tour','A Marrakchi storyteller who knows every craftsman in the souks — and where to eat the best tanjia.',NULL,600.0,8,1,19),
(4,2,'Li Na (李娜)','MA-GT-2021-0507','Chinese, English, French','Marrakech for Chinese travellers','From Hangzhou, living in Marrakech since 2016. Licensed guide specialised in groups from China.',NULL,650.0,10,1,20),
(5,2,'Omar Aït Lahcen','MA-GT-2015-0231','Tamazight, Arabic, English','Atlas mountains & Berber villages','Grew up in the Ourika valley; leads day trips to Imlil and traditional Berber homes.',NULL,700.0,6,1,21),
(6,3,'Nadia Tazi','MA-GT-2014-0189','Arabic, French, English, Spanish','History of Fès el-Bali','Historian and official guide of the Fès medina, specialised in medersas and Andalusian heritage.',NULL,550.0,8,1,22),
(7,3,'Karim Alaoui','MA-GT-2019-0276','Arabic, Darija, English, Chinese','Tanneries & artisan workshops','Karim learned Chinese at university in Shandong and now guides Chinese visitors through Fès.',NULL,500.0,8,1,23),
(8,4,'Rachid Gnaoui','MA-GT-2016-0154','Arabic, French, English','Music, ramparts & the port','Musician and guide — expect stories about Gnaoua music, Orson Welles and the island of Mogador.',NULL,450.0,10,1,24),
(9,5,'Moha Ouhmad','MA-GT-2011-0033','Tamazight, Arabic, French, English','Camel treks & desert nights','A nomad\'s son from Erg Chebbi who has crossed these dunes since childhood.',NULL,750.0,8,1,25),
(10,6,'Imane Fassi','MA-GT-2022-0611','Arabic, French, English, Chinese','Royal Rabat & the Kasbah','Architecture graduate guiding visitors through Rabat\'s UNESCO-listed historic sites.',NULL,480.0,8,1,26);

-- guide_bookings (33 rows)
INSERT INTO guide_bookings (id,booking_no,user_id,guide_id,tour_date,people,total_price,note,status,created_at) VALUES
(1,'GB260812000052',3,1,'2026-09-02',6,585.0,'','cancelled','2026-08-12 20:29:55'),
(2,'GB260705000165',4,1,'2026-07-14',4,450.0,'','completed','2026-07-05 14:29:55'),
(3,'GB260914000230',5,3,'2026-10-08',2,600.0,'','completed','2026-09-14 19:29:55'),
(4,'GB260725000349',13,7,'2026-08-11',6,650.0,'','completed','2026-07-25 21:29:55'),
(5,'GB260917000455',3,8,'2026-10-13',1,450.0,'','completed','2026-09-17 23:29:55'),
(6,'GB260531000580',5,3,'2026-06-15',4,600.0,'','completed','2026-05-31 00:29:55'),
(7,'GB261108000672',8,6,'2026-11-26',3,550.0,'','pending','2026-11-08 19:29:55'),
(8,'GB261005000758',3,3,'2026-10-25',3,600.0,'','completed','2026-10-05 17:29:55'),
(9,'GB260906000854',7,9,'2026-09-30',4,750.0,'','completed','2026-09-06 17:29:55'),
(10,'GB261017000920',10,9,'2026-11-14',3,750.0,'','confirmed','2026-10-17 00:29:55'),
(11,'GB260628001092',3,1,'2026-07-15',1,450.0,'','completed','2026-06-28 18:29:55'),
(12,'GB261106001123',10,8,'2026-11-12',2,450.0,'','confirmed','2026-11-06 00:29:55'),
(13,'GB260628001219',4,2,'2026-07-27',1,500.0,'','completed','2026-06-28 00:29:55'),
(14,'GB260713001398',6,3,'2026-07-23',6,780.0,'','completed','2026-07-13 17:29:55'),
(15,'GB260708001434',2,7,'2026-07-18',2,500.0,'','completed','2026-07-08 17:29:55'),
(16,'GB260628001514',9,7,'2026-07-01',2,500.0,'','completed','2026-06-28 18:29:55'),
(17,'GB260822001613',10,4,'2026-09-02',6,845.0,'','completed','2026-08-22 15:29:55'),
(18,'GB260619001780',3,9,'2026-07-03',5,862.5,'','completed','2026-06-19 23:29:55'),
(19,'GB261109001831',8,7,'2026-11-19',1,500.0,'','confirmed','2026-11-09 20:29:55'),
(20,'GB261020001990',7,5,'2026-10-31',1,700.0,'','completed','2026-10-20 21:29:55'),
(21,'GB261101002014',12,9,'2026-11-15',5,862.5,'','pending','2026-11-01 14:29:55'),
(22,'GB260528002131',12,4,'2026-06-15',3,650.0,'','completed','2026-05-28 23:29:55'),
(23,'GB260529002299',11,5,'2026-06-02',3,700.0,'','completed','2026-05-29 23:29:55'),
(24,'GB260625002355',11,9,'2026-07-05',1,750.0,'','completed','2026-06-25 16:29:55'),
(25,'GB261107002466',2,4,'2026-11-23',5,747.5,'','pending','2026-11-07 23:29:55'),
(26,'GB260928002574',4,10,'2026-10-08',5,552.0,'','completed','2026-09-28 21:29:55'),
(27,'GB261018002682',9,3,'2026-10-21',1,600.0,'','completed','2026-10-18 22:29:55'),
(28,'GB260820002727',12,3,'2026-08-28',5,690.0,'','completed','2026-08-20 23:29:55'),
(29,'GB260706002853',13,2,'2026-07-29',6,650.0,'','completed','2026-07-06 15:29:55'),
(30,'GB260612002924',13,2,'2026-06-15',3,500.0,'','cancelled','2026-06-12 21:29:55'),
(31,'GB260825003082',5,7,'2026-09-16',5,575.0,'','cancelled','2026-08-25 14:29:55'),
(32,'GB260627003168',6,3,'2026-06-30',3,600.0,'','completed','2026-06-27 22:29:55'),
(33,'GB2611110029567089',2,4,'2026-11-21',2,650.0,'We would like to visit the Majorelle Garden.','pending','2026-11-09 14:29:55');

-- payments (89 rows)
INSERT INTO payments (id,transaction_no,user_id,booking_type,booking_id,method,amount,status,paid_at) VALUES
(1,'TX26111100295649971R',12,'room',1,'card',2100.0,'paid','2026-07-08 20:29:55'),
(2,'TX26111100295616202R',10,'room',2,'alipay',1170.0,'paid','2026-06-26 22:29:55'),
(3,'TX26111100295685323R',7,'room',3,'card',1100.0,'paid','2026-07-15 15:29:55'),
(4,'TX26111100295677494R',10,'room',4,'unionpay',6500.0,'paid','2026-09-05 16:29:55'),
(5,'TX26111100295679468R',6,'room',8,'card',1450.0,'paid','2026-09-03 14:29:55'),
(6,'TX26111100295604579R',5,'room',9,'card',5200.0,'paid','2026-09-05 17:29:55'),
(7,'TX261111002956023110R',6,'room',10,'alipay',1050.0,'paid','2026-08-21 16:29:55'),
(8,'TX261111002956765911R',13,'room',11,'card',3150.0,'paid','2026-07-11 19:29:55'),
(9,'TX261111002956120612R',9,'room',12,'unionpay',820.0,'paid','2026-11-07 15:29:55'),
(10,'TX261111002956717813R',5,'room',13,'alipay',7500.0,'paid','2026-09-08 16:29:55'),
(11,'TX261111002956893414R',5,'room',14,'wechat',1760.0,'paid','2026-07-12 16:29:55'),
(12,'TX261111002956524015R',10,'room',15,'alipay',3300.0,'paid','2026-07-28 21:29:55'),
(13,'TX261111002956369016R',7,'room',16,'card',1050.0,'paid','2026-05-29 16:29:55'),
(14,'TX261111002956237117R',9,'room',17,'wechat',2300.0,'paid','2026-06-17 15:29:55'),
(15,'TX261111002956809618R',12,'room',18,'alipay',5200.0,'paid','2026-10-24 21:29:55'),
(16,'TX261111002956579019R',10,'room',19,'card',2500.0,'paid','2026-10-29 14:29:55'),
(17,'TX261111002956955921R',10,'room',21,'wechat',8400.0,'paid','2026-07-27 22:29:55'),
(18,'TX261111002956427222R',4,'room',22,'card',4800.0,'paid','2026-08-19 23:29:55'),
(19,'TX261111002956801823R',3,'room',23,'alipay',1860.0,'paid','2026-07-17 16:29:55'),
(20,'TX261111002956249224R',12,'room',24,'unionpay',1760.0,'paid','2026-06-17 15:29:55'),
(21,'TX261111002956410125R',4,'room',25,'card',880.0,'paid','2026-10-16 22:29:55'),
(22,'TX261111002956235026R',3,'room',26,'alipay',3750.0,'paid','2026-07-04 23:29:55'),
(23,'TX261111002956906927R',6,'room',27,'alipay',2100.0,'paid','2026-07-27 21:29:55'),
(24,'TX261111002956083628R',9,'room',28,'unionpay',4500.0,'paid','2026-06-08 18:29:55'),
(25,'TX261111002956196729R',10,'room',29,'wechat',3300.0,'paid','2026-09-08 00:29:55'),
(26,'TX261111002956172330R',8,'room',30,'alipay',1650.0,'paid','2026-08-21 19:29:55'),
(27,'TX261111002956699531R',3,'room',31,'alipay',1560.0,'paid','2026-10-11 19:29:55'),
(28,'TX261111002956373532R',11,'room',32,'card',8400.0,'paid','2026-10-09 18:29:55'),
(29,'TX261111002956416133R',2,'room',33,'alipay',4400.0,'paid','2026-05-25 20:29:55'),
(30,'TX261111002956659834R',7,'room',34,'card',4750.0,'paid','2026-10-06 22:29:55'),
(31,'TX261111002956783937R',8,'room',37,'wechat',4250.0,'paid','2026-08-10 19:29:55'),
(32,'TX261111002956543938R',9,'room',38,'wechat',3000.0,'paid','2026-06-15 14:29:55'),
(33,'TX261111002956152839R',2,'room',39,'wechat',3400.0,'paid','2026-08-12 14:29:55'),
(34,'TX261111002956150240R',13,'room',40,'wechat',2700.0,'paid','2026-10-16 15:29:55'),
(35,'TX261111002956516841R',3,'room',41,'card',1440.0,'paid','2026-10-05 20:29:55'),
(36,'TX261111002956436942R',6,'room',42,'card',2550.0,'paid','2026-08-27 22:29:55'),
(37,'TX261111002956917243R',10,'room',43,'alipay',1100.0,'paid','2026-09-28 19:29:55'),
(38,'TX261111002956328844R',3,'room',44,'alipay',620.0,'paid','2026-07-02 23:29:55'),
(39,'TX261111002956170545R',4,'room',45,'alipay',1760.0,'paid','2026-06-10 23:29:55'),
(40,'TX261111002956161647R',9,'room',47,'unionpay',5500.0,'paid','2026-07-06 21:29:55'),
(41,'TX261111002956416248R',9,'room',48,'unionpay',3000.0,'paid','2026-08-23 19:29:55'),
(42,'TX261111002956230349R',7,'room',49,'alipay',2400.0,'paid','2026-05-26 22:29:55'),
(43,'TX261111002956970250R',7,'room',50,'card',6500.0,'paid','2026-08-13 21:29:55'),
(44,'TX261111002956911651R',7,'room',51,'alipay',2850.0,'paid','2026-10-11 20:29:55'),
(45,'TX261111002956777552R',3,'room',52,'alipay',4500.0,'paid','2026-09-03 14:29:55'),
(46,'TX261111002956783254R',7,'room',54,'wechat',2500.0,'paid','2026-10-26 20:29:55'),
(47,'TX261111002956722755R',7,'room',55,'alipay',4100.0,'paid','2026-06-15 17:29:55'),
(48,'TX261111002956640356R',12,'room',56,'unionpay',480.0,'paid','2026-09-03 17:29:55'),
(49,'TX261111002956581357R',5,'room',57,'alipay',540.0,'paid','2026-06-26 19:29:55'),
(50,'TX261111002956562958R',11,'room',58,'wechat',1950.0,'paid','2026-07-27 22:29:55');
INSERT INTO payments (id,transaction_no,user_id,booking_type,booking_id,method,amount,status,paid_at) VALUES
(51,'TX261111002956648359R',4,'room',59,'wechat',1960.0,'paid','2026-06-23 14:29:55'),
(52,'TX261111002956230260R',7,'room',60,'wechat',4600.0,'paid','2026-09-08 00:29:55'),
(53,'TX261111002956519663R',3,'room',63,'wechat',3900.0,'paid','2026-07-03 17:29:55'),
(54,'TX261111002956022064R',3,'room',64,'alipay',7200.0,'paid','2026-06-20 16:29:55'),
(55,'TX261111002956594265R',2,'room',65,'unionpay',2900.0,'paid','2026-07-15 16:29:55'),
(56,'TX261111002956723366R',10,'room',66,'alipay',3280.0,'paid','2026-08-19 15:29:55'),
(57,'TX261111002956980367R',12,'room',67,'wechat',820.0,'paid','2026-06-17 20:29:55'),
(58,'TX261111002956159368R',10,'room',68,'card',2080.0,'paid','2026-08-11 22:29:55'),
(59,'TX261111002956472969R',12,'room',69,'alipay',12000.0,'paid','2026-10-02 16:29:55'),
(60,'TX261111002956975370R',13,'room',70,'alipay',1680.0,'paid','2026-07-29 16:29:55'),
(61,'TX26111100295666682G',4,'guide',2,'alipay',450.0,'paid','2026-07-05 14:29:55'),
(62,'TX26111100295614563G',5,'guide',3,'unionpay',600.0,'paid','2026-09-14 19:29:55'),
(63,'TX26111100295658264G',13,'guide',4,'card',650.0,'paid','2026-07-25 21:29:55'),
(64,'TX26111100295621305G',3,'guide',5,'card',450.0,'paid','2026-09-17 23:29:55'),
(65,'TX26111100295667156G',5,'guide',6,'alipay',600.0,'paid','2026-05-31 00:29:55'),
(66,'TX26111100295697148G',3,'guide',8,'unionpay',600.0,'paid','2026-10-05 17:29:55'),
(67,'TX26111100295653469G',7,'guide',9,'unionpay',750.0,'paid','2026-09-06 17:29:55'),
(68,'TX261111002956815210G',10,'guide',10,'unionpay',750.0,'paid','2026-10-17 00:29:55'),
(69,'TX261111002956914311G',3,'guide',11,'card',450.0,'paid','2026-06-28 18:29:55'),
(70,'TX261111002956749012G',10,'guide',12,'wechat',450.0,'paid','2026-11-06 00:29:55'),
(71,'TX261111002956726213G',4,'guide',13,'card',500.0,'paid','2026-06-28 00:29:55'),
(72,'TX261111002956334514G',6,'guide',14,'alipay',780.0,'paid','2026-07-13 17:29:55'),
(73,'TX261111002956551615G',2,'guide',15,'card',500.0,'paid','2026-07-08 17:29:55'),
(74,'TX261111002956858316G',9,'guide',16,'unionpay',500.0,'paid','2026-06-28 18:29:55'),
(75,'TX261111002956136517G',10,'guide',17,'wechat',845.0,'paid','2026-08-22 15:29:55'),
(76,'TX261111002956321918G',3,'guide',18,'alipay',862.5,'paid','2026-06-19 23:29:55'),
(77,'TX261111002956622519G',8,'guide',19,'unionpay',500.0,'paid','2026-11-09 20:29:55'),
(78,'TX261111002956619320G',7,'guide',20,'card',700.0,'paid','2026-10-20 21:29:55'),
(79,'TX261111002956156422G',12,'guide',22,'card',650.0,'paid','2026-05-28 23:29:55'),
(80,'TX261111002956042023G',11,'guide',23,'card',700.0,'paid','2026-05-29 23:29:55'),
(81,'TX261111002956004924G',11,'guide',24,'alipay',750.0,'paid','2026-06-25 16:29:55'),
(82,'TX261111002956949426G',4,'guide',26,'card',552.0,'paid','2026-09-28 21:29:55'),
(83,'TX261111002956379527G',9,'guide',27,'card',600.0,'paid','2026-10-18 22:29:55'),
(84,'TX261111002956395928G',12,'guide',28,'alipay',690.0,'paid','2026-08-20 23:29:55'),
(85,'TX261111002956687629G',13,'guide',29,'unionpay',650.0,'paid','2026-07-06 15:29:55'),
(86,'TX261111002956846732G',6,'guide',32,'unionpay',600.0,'paid','2026-06-27 22:29:55'),
(87,'TX261111002956636471R',2,'room',71,'card',1860.0,'paid','2026-10-09 21:29:55'),
(88,'TX261111002956305272R',2,'room',72,'unionpay',2300.0,'paid','2026-11-09 22:29:55'),
(89,'TXAL2611230316575317',16,'room',74,'alipay',23100.0,'paid','2026-11-23 03:16:57');

-- reviews (54 rows)
INSERT INTO reviews (id,user_id,target_type,target_id,rating,comment,is_visible,created_at,reply,reply_by,replied_at) VALUES
(1,12,'riad',11,5,'庭院非常漂亮，房东很热情，早餐丰富，强烈推荐！',1,'2026-08-02 19:29:55','Thank you for your kind words — we hope to welcome you again in Morocco!',1,'2026-11-25 17:04:06'),
(2,7,'riad',5,4,'Superbe terrasse avec vue. Le thé à la menthe offert à l\'arrivée !',1,'2026-08-15 18:29:55',NULL,NULL,NULL),
(3,10,'riad',12,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-10-10 00:29:55','شكراً جزيلاً! Thank you, our team was happy to host you.',1,'2026-11-25 20:04:06'),
(4,6,'riad',3,4,'Superbe terrasse avec vue. Le thé à la menthe offert à l\'arrivée !',1,'2026-09-07 19:29:55',NULL,NULL,NULL),
(5,5,'riad',10,4,'Superbe terrasse avec vue. Le thé à la menthe offert à l\'arrivée !',1,'2026-09-23 22:29:55','Merci beaucoup pour votre avis, à bientôt !',1,'2026-11-25 16:04:06'),
(6,5,'riad',7,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-08-23 15:29:55',NULL,NULL,NULL),
(7,10,'riad',4,5,'庭院非常漂亮，房东很热情，早餐丰富，强烈推荐！',1,'2026-08-27 00:29:55',NULL,NULL,NULL),
(8,7,'riad',11,5,'The host gave us great tips for restaurants. Felt like home.',1,'2026-06-24 23:29:55',NULL,NULL,NULL),
(9,9,'riad',6,4,'Superbe terrasse avec vue. Le thé à la menthe offert à l\'arrivée !',1,'2026-07-31 15:29:55',NULL,NULL,NULL),
(10,10,'riad',6,3,'Nice place but the room was smaller than in the photos.',1,'2026-08-08 20:29:55',NULL,NULL,NULL),
(11,4,'riad',6,5,'Magnifique riad, personnel adorable, on reviendra !',1,'2026-09-28 21:29:55',NULL,NULL,NULL),
(12,3,'riad',1,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-09-02 19:29:55',NULL,NULL,NULL),
(13,12,'riad',7,4,'位置很好，步行可到老城中心，晚上很安静。',1,'2026-07-26 14:29:55',NULL,NULL,NULL),
(14,4,'riad',7,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-11-05 14:29:55',NULL,NULL,NULL),
(15,3,'riad',8,5,'庭院非常漂亮，房东很热情，早餐丰富，强烈推荐！',1,'2026-07-31 00:29:55',NULL,NULL,NULL),
(16,6,'riad',6,5,'The host gave us great tips for restaurants. Felt like home.',1,'2026-07-31 19:29:55',NULL,NULL,NULL),
(17,9,'riad',10,5,'庭院非常漂亮，房东很热情，早餐丰富，强烈推荐！',1,'2026-07-26 14:29:55',NULL,NULL,NULL),
(18,10,'riad',5,4,'位置很好，步行可到老城中心，晚上很安静。',1,'2026-10-07 23:29:55',NULL,NULL,NULL),
(19,8,'riad',4,5,'庭院非常漂亮，房东很热情，早餐丰富，强烈推荐！',1,'2026-10-01 22:29:55',NULL,NULL,NULL),
(20,11,'riad',6,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-11-07 22:29:55',NULL,NULL,NULL),
(21,2,'riad',7,4,'Superbe terrasse avec vue. Le thé à la menthe offert à l\'arrivée !',1,'2026-07-06 18:29:55',NULL,NULL,NULL),
(22,8,'riad',12,4,'Superbe terrasse avec vue. Le thé à la menthe offert à l\'arrivée !',1,'2026-09-01 16:29:55',NULL,NULL,NULL),
(23,2,'riad',12,4,'位置很好，步行可到老城中心，晚上很安静。',1,'2026-09-21 22:29:55',NULL,NULL,NULL),
(24,13,'riad',9,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-10-25 16:29:55',NULL,NULL,NULL),
(25,3,'riad',2,5,'Magnifique riad, personnel adorable, on reviendra !',1,'2026-11-04 22:29:55',NULL,NULL,NULL),
(26,6,'riad',12,4,'Superbe terrasse avec vue. Le thé à la menthe offert à l\'arrivée !',1,'2026-10-06 18:29:55',NULL,NULL,NULL),
(27,9,'riad',5,5,'庭院非常漂亮，房东很热情，早餐丰富，强烈推荐！',1,'2026-07-21 23:29:55',NULL,NULL,NULL),
(28,7,'riad',12,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-09-16 18:29:55',NULL,NULL,NULL),
(29,7,'riad',4,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-11-06 16:29:55',NULL,NULL,NULL),
(30,3,'riad',10,5,'The host gave us great tips for restaurants. Felt like home.',1,'2026-09-29 14:29:55',NULL,NULL,NULL),
(31,7,'riad',2,5,'Magnifique riad, personnel adorable, on reviendra !',1,'2026-08-03 14:29:55',NULL,NULL,NULL),
(32,12,'riad',2,5,'庭院非常漂亮，房东很热情，早餐丰富，强烈推荐！',1,'2026-09-27 16:29:55',NULL,NULL,NULL),
(33,5,'riad',9,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-06-30 20:29:55',NULL,NULL,NULL),
(34,4,'riad',1,4,'Superbe terrasse avec vue. Le thé à la menthe offert à l\'arrivée !',1,'2026-07-30 20:29:55',NULL,NULL,NULL),
(35,2,'riad',3,4,'位置很好，步行可到老城中心，晚上很安静。',1,'2026-08-04 17:29:55',NULL,NULL,NULL),
(36,10,'riad',2,4,'Very clean and authentic. A bit hard to find the first time in the medina.',1,'2026-09-18 22:29:55',NULL,NULL,NULL),
(37,12,'riad',3,5,'庭院非常漂亮，房东很热情，早餐丰富，强烈推荐！',1,'2026-11-05 17:29:55',NULL,NULL,NULL),
(38,13,'guide',7,5,'导游很有耐心，带我们拍了很多好看的照片。',1,'2026-08-10 15:29:55','Thank you! It was a pleasure to show you my city. 谢谢！',23,'2026-11-26 12:04:06'),
(39,3,'guide',8,5,'Knew everyone in the souks, we never felt like tourists.',1,'2026-10-12 23:29:55','Thank you! It was a pleasure to show you my city. 谢谢！',24,'2026-11-26 22:04:06'),
(40,5,'guide',3,4,'Great day, a bit long for our kids but very interesting.',1,'2026-06-14 20:29:55','Thank you! It was a pleasure to show you my city. 谢谢！',19,'2026-11-26 21:04:06'),
(41,3,'guide',3,5,'Our guide spoke excellent Chinese and explained the history very clearly. 讲解非常专业！',1,'2026-10-24 14:29:55',NULL,NULL,NULL),
(42,3,'guide',1,5,'Guide passionnant, on a appris énormément sur la médina.',1,'2026-07-14 15:29:55',NULL,NULL,NULL),
(43,4,'guide',2,5,'Our guide spoke excellent Chinese and explained the history very clearly. 讲解非常专业！',1,'2026-07-26 19:29:55',NULL,NULL,NULL),
(44,6,'guide',3,5,'导游很有耐心，带我们拍了很多好看的照片。',1,'2026-07-22 19:29:55',NULL,NULL,NULL),
(45,2,'guide',7,5,'Guide passionnant, on a appris énormément sur la médina.',1,'2026-07-17 15:29:55',NULL,NULL,NULL),
(46,9,'guide',7,5,'Knew everyone in the souks, we never felt like tourists.',1,'2026-06-30 20:29:55',NULL,NULL,NULL),
(47,10,'guide',4,5,'导游很有耐心，带我们拍了很多好看的照片。',1,'2026-09-01 22:29:55',NULL,NULL,NULL),
(48,3,'guide',9,5,'Our guide spoke excellent Chinese and explained the history very clearly. 讲解非常专业！',1,'2026-07-02 23:29:55',NULL,NULL,NULL),
(49,7,'guide',5,5,'Our guide spoke excellent Chinese and explained the history very clearly. 讲解非常专业！',1,'2026-10-30 17:29:55',NULL,NULL,NULL),
(50,12,'guide',4,5,'Knew everyone in the souks, we never felt like tourists.',1,'2026-06-15 00:29:55',NULL,NULL,NULL);
INSERT INTO reviews (id,user_id,target_type,target_id,rating,comment,is_visible,created_at,reply,reply_by,replied_at) VALUES
(51,11,'guide',5,5,'导游很有耐心，带我们拍了很多好看的照片。',1,'2026-06-01 14:29:55',NULL,NULL,NULL),
(52,11,'guide',9,5,'Guide passionnant, on a appris énormément sur la médina.',1,'2026-07-04 23:29:55',NULL,NULL,NULL),
(53,4,'guide',10,4,'Great day, a bit long for our kids but very interesting.',1,'2026-10-07 14:29:55',NULL,NULL,NULL),
(54,9,'guide',3,5,'Knew everyone in the souks, we never felt like tourists.',1,'2026-10-20 17:29:55',NULL,NULL,NULL);

-- riad_photos (60 rows)
INSERT INTO riad_photos (id,riad_id,path,caption,sort_order,created_at) VALUES
(1,1,'img/photos/riad-pool-patio.jpg','Patio with zellige plunge pool',0,'2026-11-27 22:04:06'),
(2,1,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',1,'2026-11-27 22:04:06'),
(3,1,'img/photos/riad-suite.jpg','Suite with carved headboard',2,'2026-11-27 22:04:06'),
(4,1,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',3,'2026-11-27 22:04:06'),
(5,1,'img/photos/chefchaouen-terrace.jpg','Terrace over the blue medina',4,'2026-11-27 22:04:06'),
(6,2,'img/photos/chefchaouen-terrace.jpg','Terrace over the blue medina',0,'2026-11-27 22:04:06'),
(7,2,'img/photos/riad-pool-patio.jpg','Patio with zellige plunge pool',1,'2026-11-27 22:04:06'),
(8,2,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',2,'2026-11-27 22:04:06'),
(9,2,'img/photos/riad-suite.jpg','Suite with carved headboard',3,'2026-11-27 22:04:06'),
(10,2,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',4,'2026-11-27 22:04:06'),
(11,3,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',0,'2026-11-27 22:04:06'),
(12,3,'img/photos/riad-suite.jpg','Suite with carved headboard',1,'2026-11-27 22:04:06'),
(13,3,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',2,'2026-11-27 22:04:06'),
(14,3,'img/photos/riad-night-fountain.jpg','Courtyard fountain at night',3,'2026-11-27 22:04:06'),
(15,3,'img/photos/riad-pool-patio.jpg','Patio with zellige plunge pool',4,'2026-11-27 22:04:06'),
(16,4,'img/photos/riad-pool-patio.jpg','Patio with zellige plunge pool',0,'2026-11-27 22:04:06'),
(17,4,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',1,'2026-11-27 22:04:06'),
(18,4,'img/photos/riad-suite.jpg','Suite with carved headboard',2,'2026-11-27 22:04:06'),
(19,4,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',3,'2026-11-27 22:04:06'),
(20,4,'img/photos/riad-night-fountain.jpg','Courtyard fountain at night',4,'2026-11-27 22:04:06'),
(21,5,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',0,'2026-11-27 22:04:06'),
(22,5,'img/photos/riad-suite.jpg','Suite with carved headboard',1,'2026-11-27 22:04:06'),
(23,5,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',2,'2026-11-27 22:04:06'),
(24,5,'img/photos/riad-night-fountain.jpg','Courtyard fountain at night',3,'2026-11-27 22:04:06'),
(25,5,'img/photos/riad-pool-patio.jpg','Patio with zellige plunge pool',4,'2026-11-27 22:04:06'),
(26,6,'img/photos/riad-green-atrium.jpg','Atrium with green-tiled galleries',0,'2026-11-27 22:04:06'),
(27,6,'img/photos/riad-night-fountain.jpg','Courtyard fountain at night',1,'2026-11-27 22:04:06'),
(28,6,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',2,'2026-11-27 22:04:06'),
(29,6,'img/photos/riad-suite.jpg','Suite with carved headboard',3,'2026-11-27 22:04:06'),
(30,6,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',4,'2026-11-27 22:04:06'),
(31,7,'img/photos/riad-night-fountain.jpg','Courtyard fountain at night',0,'2026-11-27 22:04:06'),
(32,7,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',1,'2026-11-27 22:04:06'),
(33,7,'img/photos/riad-suite.jpg','Suite with carved headboard',2,'2026-11-27 22:04:06'),
(34,7,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',3,'2026-11-27 22:04:06'),
(35,7,'img/photos/riad-green-atrium.jpg','Atrium with green-tiled galleries',4,'2026-11-27 22:04:06'),
(36,8,'img/photos/riad-pool-patio.jpg','Patio with zellige plunge pool',0,'2026-11-27 22:04:06'),
(37,8,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',1,'2026-11-27 22:04:06'),
(38,8,'img/photos/riad-suite.jpg','Suite with carved headboard',2,'2026-11-27 22:04:06'),
(39,8,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',3,'2026-11-27 22:04:06'),
(40,9,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',0,'2026-11-27 22:04:06'),
(41,9,'img/photos/riad-suite.jpg','Suite with carved headboard',1,'2026-11-27 22:04:06'),
(42,9,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',2,'2026-11-27 22:04:06'),
(43,9,'img/photos/riad-pool-patio.jpg','Patio with zellige plunge pool',3,'2026-11-27 22:04:06'),
(44,10,'img/photos/kasbah-sunset.jpg','Kasbah at sunset',0,'2026-11-27 22:04:06'),
(45,10,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',1,'2026-11-27 22:04:06'),
(46,10,'img/photos/riad-suite.jpg','Suite with carved headboard',2,'2026-11-27 22:04:06'),
(47,10,'img/photos/riad-pool-patio.jpg','Patio with zellige plunge pool',3,'2026-11-27 22:04:06'),
(48,11,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',0,'2026-11-27 22:04:06'),
(49,11,'img/photos/riad-suite.jpg','Suite with carved headboard',1,'2026-11-27 22:04:06'),
(50,11,'img/photos/riad-pool-patio.jpg','Patio with zellige plunge pool',2,'2026-11-27 22:04:06');
INSERT INTO riad_photos (id,riad_id,path,caption,sort_order,created_at) VALUES
(51,11,'img/photos/kasbah-sunset.jpg','Kasbah at sunset',3,'2026-11-27 22:04:06'),
(52,12,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',0,'2026-11-27 22:04:06'),
(53,12,'img/photos/riad-night-fountain.jpg','Courtyard fountain at night',1,'2026-11-27 22:04:06'),
(54,12,'img/photos/riad-suite.jpg','Suite with carved headboard',2,'2026-11-27 22:04:06'),
(55,12,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',3,'2026-11-27 22:04:06'),
(56,13,'img/photos/riad-night-fountain.jpg','Courtyard fountain at night',0,'2026-11-27 22:04:06'),
(57,13,'img/photos/riad-arcade-courtyard.jpg','Arcaded courtyard with lanterns',1,'2026-11-27 22:04:06'),
(58,13,'img/photos/riad-suite.jpg','Suite with carved headboard',2,'2026-11-27 22:04:06'),
(59,13,'img/photos/riad-salon.jpg','Moroccan salon with fireplace',3,'2026-11-27 22:04:06'),
(60,13,'img/photos/riad-green-atrium.jpg','Atrium with green-tiled galleries',4,'2026-11-27 22:04:06');

-- messages (4 rows)
INSERT INTO messages (id,guide_booking_id,sender_id,body,is_read,created_at) VALUES
(1,33,2,'Hello Li Na! Could we start at 9 am to avoid the heat?',1,'2026-11-27 21:34:06'),
(2,33,20,'你好！Of course — 9:00 at the Koutoubia mosque entrance. I will wear a blue scarf.',1,'2026-11-27 21:38:06'),
(3,33,2,'Perfect, thank you. Is the Majorelle Garden open on that day?',1,'2026-11-27 21:44:06'),
(4,33,20,'Yes, I will book the tickets for you. See you soon!',1,'2026-11-27 21:52:06');

-- review_photos (4 rows)
INSERT INTO review_photos (id,review_id,path,created_at) VALUES
(1,1,'img/photos/riad-salon.jpg','2026-11-24 14:04:06'),
(2,2,'img/photos/riad-arcade-courtyard.jpg','2026-11-24 21:04:06'),
(3,3,'img/photos/riad-arcade-courtyard.jpg','2026-11-24 17:04:06'),
(4,4,'img/photos/riad-arcade-courtyard.jpg','2026-11-24 13:04:06');

SET FOREIGN_KEY_CHECKS = 1;
