"""Demo data: cities, riads, rooms, guides, users, bookings, payments, reviews.

All riads, guides and people are fictional. Dates are generated relative to
today so the dashboard always shows the last six months of activity.
"""
import datetime
import random

from werkzeug.security import generate_password_hash

from . import services as svc

CITIES = [
    # en, fr, zh, ar, region, theme, description
    ("Chefchaouen", "Chefchaouen", "舍夫沙万", "شفشاون", "Tanger-Tétouan-Al Hoceïma", "blue",
     "The blue pearl of the Rif mountains: blue-washed alleys, mountain springs and a calm medina."),
    ("Marrakech", "Marrakech", "马拉喀什", "مراكش", "Marrakech-Safi", "terracotta",
     "The red city: Jemaa el-Fna square, souks, gardens and the Atlas mountains on the horizon."),
    ("Fès", "Fès", "非斯", "فاس", "Fès-Meknès", "green",
     "Home of Fès el-Bali, one of the largest car-free medinas in the world, and its leather tanneries."),
    ("Essaouira", "Essaouira", "索维拉", "الصويرة", "Marrakech-Safi", "teal",
     "A windy Atlantic port with white-and-blue houses, ramparts, fresh fish and Gnaoua music."),
    ("Merzouga", "Merzouga", "梅尔祖卡", "مرزوكة", "Drâa-Tafilalet", "sand",
     "Gateway to the Erg Chebbi dunes: camel treks, desert camps and starry nights."),
    ("Rabat", "Rabat", "拉巴特", "الرباط", "Rabat-Salé-Kénitra", "blue",
     "The calm capital by the ocean, with the Kasbah of the Udayas and the Hassan Tower."),
]

RIADS = [
    # city index, name, address, stars, amenities, description, rooms[(name, type, cap, price)]
    (0, "Dar Azraq", "Derb Souika 12, Medina, Chefchaouen", 4, "Rooftop terrace, Mountain view, Breakfast, Wi-Fi",
     "A blue-washed family house with a rooftop terrace facing the Rif mountains. Breakfast with fresh msemen and local honey.",
     [("Rif View Room", "double", 2, 620), ("Indigo Suite", "suite", 3, 980), ("Little Blue Room", "single", 1, 390)]),
    (0, "Riad Ras El Ma", "Rue Ras El Ma 4, Chefchaouen", 3, "Courtyard, Breakfast, Wi-Fi, Near the waterfall",
     "Five minutes from the Ras El Ma spring, a quiet riad with a tiled courtyard and orange tree.",
     [("Orange Tree Room", "double", 2, 480), ("Family Room", "family", 4, 820)]),
    (1, "Riad Yasmine Rouge", "Derb Arset Aouzal 21, Medina, Marrakech", 5, "Plunge pool, Hammam, Rooftop, Airport transfer",
     "A five-star riad around a green-tiled plunge pool, ten minutes' walk from Jemaa el-Fna. Private hammam on request.",
     [("Jasmine Suite", "suite", 3, 2400), ("Majorelle Room", "double", 2, 1450), ("Atlas Twin", "twin", 2, 1300)]),
    (1, "Dar Koutoubia", "Derb Sidi Bouloukat 7, Marrakech", 4, "Courtyard, Breakfast, Cooking class, Wi-Fi",
     "Traditional house with carved cedar ceilings and a cooking class to learn tagine and couscous.",
     [("Cedar Room", "double", 2, 950), ("Spice Family Room", "family", 5, 1650), ("Saffron Single", "single", 1, 600)]),
    (1, "Riad Palmeraie", "Route de Fès km 6, Palmeraie, Marrakech", 4, "Garden, Pool, Parking, Breakfast",
     "A garden riad among palm trees outside the medina, quiet and ideal for families.",
     [("Garden Room", "double", 2, 1100), ("Palm Family Suite", "family", 4, 1900)]),
    (2, "Dar Fassia", "Derb Bennis 3, Fès el-Bali", 5, "Zellige courtyard, Hammam, Rooftop, Breakfast",
     "A 19th-century palace with original zellige mosaics and a rooftop overlooking the tanneries.",
     [("Royal Suite", "suite", 3, 2100), ("Zellige Room", "double", 2, 1200), ("Andalous Twin", "twin", 2, 1150)]),
    (2, "Riad Karaouiyine", "Derb Lamtiyine 18, Fès", 3, "Courtyard, Breakfast, Wi-Fi",
     "Simple and warm, steps from the Al Quaraouiyine mosque and the copper souk.",
     [("Scholar Room", "double", 2, 520), ("Courtyard Family", "family", 4, 880), ("Student Single", "single", 1, 330)]),
    (3, "Dar Mogador", "Rue Ibn Rochd 9, Medina, Essaouira", 4, "Sea view, Rooftop, Breakfast, Wi-Fi",
     "White-and-blue riad by the ramparts with ocean views and grilled sardines at the port nearby.",
     [("Ocean Room", "double", 2, 780), ("Gnaoua Suite", "suite", 3, 1250)]),
    (3, "Riad Alizé", "Derb Laalouj 15, Essaouira", 3, "Terrace, Breakfast, Surf storage",
     "Named after the trade winds, a relaxed riad popular with surfers and musicians.",
     [("Wind Room", "double", 2, 560), ("Surf Twin", "twin", 2, 540), ("Family Loft", "family", 4, 900)]),
    (4, "Kasbah Erg Chebbi", "Hassi Labied, Merzouga", 4, "Desert view, Pool, Camel trek, Dinner",
     "An adobe kasbah at the foot of the dunes. Sunset camel trek and Berber dinner included.",
     [("Dune View Room", "double", 2, 900), ("Nomad Family Room", "family", 5, 1500)]),
    (4, "Desert Star Camp", "Erg Chebbi, Merzouga", 3, "Luxury tents, Dinner, Stargazing",
     "Comfortable tents in the middle of the dunes, with drums around the fire and a sky full of stars.",
     [("Star Tent", "double", 2, 1050), ("Caravan Tent", "family", 4, 1700)]),
    (5, "Riad Oudaya", "Rue Jamaa 22, Kasbah des Oudayas, Rabat", 4, "Ocean view, Breakfast, Wi-Fi",
     "Inside the blue-and-white Kasbah of the Udayas, with a terrace above the Bouregreg river mouth.",
     [("Bouregreg Room", "double", 2, 850), ("Kasbah Suite", "suite", 3, 1300), ("Andalusian Single", "single", 1, 520)]),
]

GUIDES = [
    # city, name, licence, languages, speciality, price, max_group, bio
    (0, "Youssef El Amrani", "MA-GT-2017-0112", "Arabic, Darija, Spanish, English", "Rif mountain hikes & Akchour waterfalls", 450, 8,
     "Born in Chefchaouen, Youssef has guided hikers in Talassemtane National Park for nine years."),
    (0, "Salma Bennani", "MA-GT-2020-0318", "Arabic, Darija, French, Chinese", "Medina photography walks", 500, 6,
     "Salma studied Chinese in Tangier and loves showing visitors the best photo spots in the blue city."),
    (1, "Hassan Ouzzine", "MA-GT-2012-0045", "Arabic, Tamazight, French, English", "Souks, crafts & food tour", 600, 8,
     "A Marrakchi storyteller who knows every craftsman in the souks — and where to eat the best tanjia."),
    (1, "Li Na (李娜)", "MA-GT-2021-0507", "Chinese, English, French", "Marrakech for Chinese travellers", 650, 10,
     "From Hangzhou, living in Marrakech since 2016. Licensed guide specialised in groups from China."),
    (1, "Omar Aït Lahcen", "MA-GT-2015-0231", "Tamazight, Arabic, English", "Atlas mountains & Berber villages", 700, 6,
     "Grew up in the Ourika valley; leads day trips to Imlil and traditional Berber homes."),
    (2, "Nadia Tazi", "MA-GT-2014-0189", "Arabic, French, English, Spanish", "History of Fès el-Bali", 550, 8,
     "Historian and official guide of the Fès medina, specialised in medersas and Andalusian heritage."),
    (2, "Karim Alaoui", "MA-GT-2019-0276", "Arabic, Darija, English, Chinese", "Tanneries & artisan workshops", 500, 8,
     "Karim learned Chinese at university in Shandong and now guides Chinese visitors through Fès."),
    (3, "Rachid Gnaoui", "MA-GT-2016-0154", "Arabic, French, English", "Music, ramparts & the port", 450, 10,
     "Musician and guide — expect stories about Gnaoua music, Orson Welles and the island of Mogador."),
    (4, "Moha Ouhmad", "MA-GT-2011-0033", "Tamazight, Arabic, French, English", "Camel treks & desert nights", 750, 8,
     "A nomad's son from Erg Chebbi who has crossed these dunes since childhood."),
    (5, "Imane Fassi", "MA-GT-2022-0611", "Arabic, French, English, Chinese", "Royal Rabat & the Kasbah", 480, 8,
     "Architecture graduate guiding visitors through Rabat's UNESCO-listed historic sites."),
]

USERS = [
    # username, full name, email, nationality
    ("lihua", "Li Hua", "lihua@example.com", "China"),
    ("wangwei", "Wang Wei", "wangwei@example.com", "China"),
    ("zhangmin", "Zhang Min", "zhangmin@example.com", "China"),
    ("sophie", "Sophie Martin", "sophie@example.com", "France"),
    ("lucas", "Lucas Bernard", "lucas@example.com", "France"),
    ("john", "John Carter", "john@example.com", "United Kingdom"),
    ("carlos", "Carlos Ruiz", "carlos@example.com", "Spain"),
    ("fatima", "Fatima Zahra Idrissi", "fatima@example.com", "Morocco"),
    ("emma", "Emma Schneider", "emma@example.com", "Germany"),
    ("yuki", "Yuki Tanaka", "yuki@example.com", "Japan"),
    ("chenjie", "Chen Jie", "chenjie@example.com", "China"),
]

RIAD_REVIEWS = [
    (5, "Beautiful courtyard and the breakfast on the terrace was unforgettable."),
    (5, "庭院非常漂亮，房东很热情，早餐丰富，强烈推荐！"),
    (4, "Very clean and authentic. A bit hard to find the first time in the medina."),
    (5, "Magnifique riad, personnel adorable, on reviendra !"),
    (4, "位置很好，步行可到老城中心，晚上很安静。"),
    (5, "The host gave us great tips for restaurants. Felt like home."),
    (3, "Nice place but the room was smaller than in the photos."),
    (4, "Superbe terrasse avec vue. Le thé à la menthe offert à l'arrivée !"),
]
GUIDE_REVIEWS = [
    (5, "Our guide spoke excellent Chinese and explained the history very clearly. 讲解非常专业！"),
    (5, "Knew everyone in the souks, we never felt like tourists."),
    (4, "Great day, a bit long for our kids but very interesting."),
    (5, "Guide passionnant, on a appris énormément sur la médina."),
    (5, "导游很有耐心，带我们拍了很多好看的照片。"),
]


def seed(db, rng_seed=2026):
    rng = random.Random(rng_seed)
    today = svc.today()
    now = datetime.datetime.now()

    def ts(days_ago, hour=None):
        t = now - datetime.timedelta(days=days_ago, hours=rng.randint(0, 10) if hour is None else 0)
        return t.strftime("%Y-%m-%d %H:%M:%S")

    for c in CITIES:
        db.execute("INSERT INTO cities (name_en, name_fr, name_zh, name_ar, region, theme, description)"
                   " VALUES (?, ?, ?, ?, ?, ?, ?)", c)
    city_ids = [r["id"] for r in db.query("SELECT id FROM cities ORDER BY id")]

    admin_pw = generate_password_hash("Admin123")
    user_pw = generate_password_hash("Pass1234")
    db.execute("INSERT INTO users (username, email, password_hash, full_name, phone, nationality, role, is_active, created_at)"
               " VALUES ('admin', 'admin@marhaba.ma', ?, 'Platform Administrator', '+212 600 000 000', 'Morocco', 'admin', 1, ?)",
               (admin_pw, ts(200)))
    db.execute("INSERT INTO users (username, email, password_hash, full_name, phone, nationality, role, is_active, created_at)"
               " VALUES ('tourist', 'tourist@example.com', ?, 'Demo Tourist', '+86 138 0000 0000', 'China', 'tourist', 1, ?)",
               (generate_password_hash("Tourist123"), ts(190)))
    for i, (username, name, email, nat) in enumerate(USERS):
        db.execute("INSERT INTO users (username, email, password_hash, full_name, phone, nationality, role, is_active, created_at)"
                   " VALUES (?, ?, ?, ?, '', ?, 'tourist', 1, ?)", (username, email, user_pw, name, nat, ts(180 - i * 12)))
    tourists = [r["id"] for r in db.query("SELECT id FROM users WHERE role = 'tourist' ORDER BY id")]

    room_ids = []
    for ci, name, addr, stars, amen, desc, rooms in RIADS:
        rid = db.execute("INSERT INTO riads (city_id, name, address, description, amenities, stars, is_active, created_at)"
                         " VALUES (?, ?, ?, ?, ?, ?, 1, ?)", (city_ids[ci], name, addr, desc, amen, stars, ts(220)))
        for rname, rtype, cap, price in rooms:
            room_ids.append((db.execute("INSERT INTO rooms (riad_id, name, room_type, capacity, price_per_night, is_active)"
                                        " VALUES (?, ?, ?, ?, ?, 1)", (rid, rname, rtype, cap, price)), rid, cap, price))
    guide_rows = []
    for ci, name, lic, langs, spec, price, mx, bio in GUIDES:
        gid = db.execute("INSERT INTO guides (city_id, name, license_no, languages, speciality, bio, price_per_day, max_group, is_active)"
                         " VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)", (city_ids[ci], name, lic, langs, spec, bio, price, mx))
        guide_rows.append({"id": gid, "price_per_day": price, "max_group": mx})
    db.commit()

    methods = ["alipay", "alipay", "wechat", "wechat", "unionpay", "card", "card"]

    def add_payment(uid, btype, bid, amount, when):
        db.execute("INSERT INTO payments (transaction_no, user_id, booking_type, booking_id, method, amount, status, paid_at)"
                   " VALUES (?, ?, ?, ?, ?, ?, 'paid', ?)",
                   (svc.make_code("TX") + str(bid) + btype[0].upper(), uid, btype, bid, rng.choice(methods), amount, when))

    # ---- room bookings spread over the last ~6 months and the next 2 months
    reviewed = set()
    for n in range(70):
        room_id, riad_id, cap, price = rng.choice(room_ids)
        uid = rng.choice(tourists)
        created_ago = rng.randint(0, 170)
        start = today - datetime.timedelta(days=created_ago) + datetime.timedelta(days=rng.randint(3, 45))
        nights = rng.randint(1, 5)
        end = start + datetime.timedelta(days=nights)
        if not svc.is_room_available(db, room_id, start, end):
            continue
        if end <= today:
            status = rng.choice(["completed"] * 5 + ["cancelled"])
        elif start <= today:
            status = "confirmed"
        else:
            status = rng.choice(["confirmed"] * 4 + ["pending", "cancelled"])
        created = ts(created_ago)
        bid = db.execute(
            "INSERT INTO room_bookings (booking_no, user_id, room_id, check_in, check_out, guests, total_price, status, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (f"RB{created[2:4]}{created[5:7]}{created[8:10]}{n:04d}{rng.randint(10, 99)}", uid, room_id,
             start.isoformat(), end.isoformat(), rng.randint(1, cap), nights * price, status, created))
        if status in ("confirmed", "completed"):
            add_payment(uid, "room", bid, nights * price, created)
        if status == "completed" and (uid, riad_id) not in reviewed and rng.random() < .75:
            reviewed.add((uid, riad_id))
            rating, text = rng.choice(RIAD_REVIEWS)
            db.execute("INSERT INTO reviews (user_id, target_type, target_id, rating, comment, is_visible, created_at)"
                       " VALUES (?, 'riad', ?, ?, ?, 1, ?)", (uid, riad_id, rating, text, ts(max(0, (today - end).days))))

    # ---- guide bookings
    for n in range(32):
        gd = rng.choice(guide_rows)
        uid = rng.choice(tourists)
        created_ago = rng.randint(0, 170)
        day = today - datetime.timedelta(days=created_ago) + datetime.timedelta(days=rng.randint(2, 30))
        if not svc.is_guide_available(db, gd["id"], day):
            continue
        if day < today:
            status = rng.choice(["completed"] * 5 + ["cancelled"])
        else:
            status = rng.choice(["confirmed"] * 3 + ["pending"])
        people = rng.randint(1, min(6, gd["max_group"]))
        total = svc.guide_price(gd, people)
        created = ts(created_ago)
        bid = db.execute(
            "INSERT INTO guide_bookings (booking_no, user_id, guide_id, tour_date, people, total_price, note, status, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, '', ?, ?)",
            (f"GB{created[2:4]}{created[5:7]}{created[8:10]}{n:04d}{rng.randint(10, 99)}", uid, gd["id"],
             day.isoformat(), people, total, status, created))
        if status in ("confirmed", "completed"):
            add_payment(uid, "guide", bid, total, created)
        if status == "completed" and (uid, -gd["id"]) not in reviewed and rng.random() < .8:
            reviewed.add((uid, -gd["id"]))
            rating, text = rng.choice(GUIDE_REVIEWS)
            db.execute("INSERT INTO reviews (user_id, target_type, target_id, rating, comment, is_visible, created_at)"
                       " VALUES (?, 'guide', ?, ?, ?, 1, ?)", (uid, gd["id"], rating, text, ts(max(0, (today - day).days))))
    db.commit()

    # ---- the demo tourist account gets a ready-to-present history
    demo = db.scalar("SELECT id FROM users WHERE username = 'tourist'")

    def demo_room(room_index, start_offset, nights, status):
        room_id, _riad, cap, price = room_ids[room_index]
        for shift in range(0, 60, 3):
            s = today + datetime.timedelta(days=start_offset - shift if start_offset < 0 else start_offset + shift)
            e = s + datetime.timedelta(days=nights)
            if svc.is_room_available(db, room_id, s, e):
                bid = db.execute(
                    "INSERT INTO room_bookings (booking_no, user_id, room_id, check_in, check_out, guests, total_price, status, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (svc.make_code("RB") + str(room_index), demo, room_id, s.isoformat(), e.isoformat(),
                     min(2, cap), nights * price, status, ts(max(1, -start_offset + 20))))
                if status in ("confirmed", "completed"):
                    add_payment(demo, "room", bid, nights * price, ts(max(1, -start_offset + 20)))
                return

    demo_room(0, -12, 3, "completed")   # Dar Azraq, past stay → can write a review
    demo_room(15, 25, 2, "confirmed")   # Dar Fassia, upcoming
    demo_room(19, 40, 2, "pending")     # Dar Mogador, waiting for payment
    li_na = guide_rows[3]
    for shift in range(10, 40):
        day = today + datetime.timedelta(days=shift)
        if svc.is_guide_available(db, li_na["id"], day):
            db.execute(
                "INSERT INTO guide_bookings (booking_no, user_id, guide_id, tour_date, people, total_price, note, status, created_at)"
                " VALUES (?, ?, ?, ?, 2, ?, 'We would like to visit the Majorelle Garden.', 'pending', ?)",
                (svc.make_code("GB"), demo, li_na["id"], day.isoformat(), svc.guide_price(li_na, 2), ts(1)))
            break
    db.commit()

    # ---- version 2 data: photos, locations, guide accounts, messages, replies
    from .upgrade import apply_v2_data

    apply_v2_data(db)
    demo_extras(db, demo, li_na["id"])


def demo_extras(db, demo, li_na_id):
    """v3 demo content: a tourist-guide chat, owner replies and review photos (only if not there yet)."""
    if db.scalar("SELECT COUNT(*) FROM messages") or db.scalar("SELECT COUNT(*) FROM review_photos"):
        return
    rng = random.Random(7)
    now = datetime.datetime.now()

    def ts(days_ago):
        return (now - datetime.timedelta(days=days_ago, hours=rng.randint(0, 10))).strftime("%Y-%m-%d %H:%M:%S")

    li_na_user = db.scalar("SELECT user_id FROM guides WHERE id = ?", (li_na_id,))
    gb = db.query("SELECT id FROM guide_bookings WHERE user_id = ? AND guide_id = ? ORDER BY id DESC",
                  (demo, li_na_id), one=True)
    if gb:
        chat = [(demo, "Hello Li Na! Could we start at 9 am to avoid the heat?", 30),
                (li_na_user, "你好！Of course — 9:00 at the Koutoubia mosque entrance. I will wear a blue scarf.", 26),
                (demo, "Perfect, thank you. Is the Majorelle Garden open on that day?", 20),
                (li_na_user, "Yes, I will book the tickets for you. See you soon!", 12)]
        for sender, body, minutes in chat:
            t = (now - datetime.timedelta(minutes=minutes)).strftime("%Y-%m-%d %H:%M:%S")
            db.execute("INSERT INTO messages (guide_booking_id, sender_id, body, is_read, created_at) VALUES (?, ?, ?, 1, ?)",
                       (gb["id"], sender, body, t))
    admin_id = db.scalar("SELECT id FROM users WHERE username = 'admin'")
    replies = ["Thank you for your kind words — we hope to welcome you again in Morocco!",
               "شكراً جزيلاً! Thank you, our team was happy to host you.",
               "Merci beaucoup pour votre avis, à bientôt !"]
    for k, rev in enumerate(db.query("SELECT id FROM reviews WHERE target_type = 'riad' ORDER BY id LIMIT 6")):
        if k % 2 == 0:
            db.execute("UPDATE reviews SET reply = ?, reply_by = ?, replied_at = ? WHERE id = ?",
                       (replies[k // 2 % 3], admin_id, ts(2), rev["id"]))
    for rev in db.query("SELECT v.id, g.user_id FROM reviews v JOIN guides g ON g.id = v.target_id"
                        " WHERE v.target_type = 'guide' ORDER BY v.id LIMIT 3"):
        db.execute("UPDATE reviews SET reply = ?, reply_by = ?, replied_at = ? WHERE id = ?",
                   ("Thank you! It was a pleasure to show you my city. 谢谢！", rev["user_id"], ts(1), rev["id"]))
    for rev in db.query("SELECT v.id, v.target_id FROM reviews v WHERE v.target_type = 'riad' ORDER BY v.id LIMIT 4"):
        photo = db.scalar("SELECT path FROM riad_photos WHERE riad_id = ? ORDER BY sort_order LIMIT 1", (rev["target_id"],))
        if photo:
            db.execute("INSERT INTO review_photos (review_id, path, created_at) VALUES (?, ?, ?)", (rev["id"], photo, ts(3)))
    db.commit()
