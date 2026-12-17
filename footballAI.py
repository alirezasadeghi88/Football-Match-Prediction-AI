

import sqlite3

# اتصال به دیتابیس فوتبال
# اگر فایل دیتابیس وجود نداشته باشد، ساخته می‌شود
conn = sqlite3.connect("football.db")

# ایجاد ابزار اجرای دستورات SQL
cursor = conn.cursor()

# ساخت جدول تیم‌ها
cursor.execute("""
CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE
)
""")

# ساخت جدول مسابقات
cursor.execute("""
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    home_team TEXT,
    away_team TEXT,
    home_goals INTEGER,
    away_goals INTEGER
)
""")

# ذخیره تغییرات در دیتابیس
conn.commit()


def add_team(name):

    try:
        # اضافه کردن نام تیم به جدول
        cursor.execute(
            "INSERT INTO teams (name) VALUES (?)",
            (name,)
        )

        # ذخیره اطلاعات
        conn.commit()

        print("تیم با موفقیت اضافه شد!")

    except sqlite3.IntegrityError:
        # جلوگیری از ثبت نام تکراری
        print("این تیم قبلاً ثبت شده است!")
        
        
def add_match(home, away, hg, ag):

    # بررسی وجود تیم‌ها در دیتابیس
    cursor.execute(
        "SELECT name FROM teams WHERE name IN (?, ?)",
        (home, away)
    )

    found = {row[0] for row in cursor.fetchall()}

    if home not in found or away not in found:
        print("یک یا هر دو تیم در دیتابیس وجود ندارند!")
        return

    # بررسی معتبر بودن اطلاعات
    if home == away or hg < 0 or ag < 0:
        print("اطلاعات مسابقه نامعتبر است!")
        return

    # ذخیره مسابقه در دیتابیس
    cursor.execute("""
        INSERT INTO matches
        (home_team, away_team, home_goals, away_goals)
        VALUES (?, ?, ?, ?)
    """, (home, away, hg, ag))

    conn.commit()

    print("مسابقه با موفقیت ذخیره شد!")
    
    
def get_stats(team):

    # دریافت مسابقات تیم از دیتابیس
    cursor.execute("""
        SELECT home_team, away_team, home_goals, away_goals
        FROM matches
        WHERE home_team = ? OR away_team = ?
    """, (team, team))

    games = cursor.fetchall()

    # بررسی وجود مسابقه
    if not games:
        return None

    # مقداردهی اولیه آمار
    gf = ga = points = wins = draws = losses = 0

    # بررسی مسابقات
    for home, away, hg, ag in games:

        # تشخیص میزبان یا مهمان بودن تیم
        if home == team:
            scored, conceded = hg, ag
        else:
            scored, conceded = ag, hg

        # محاسبه گل زده و خورده
        gf += scored
        ga += conceded

        # محاسبه نتیجه مسابقه
        if scored > conceded:
            wins += 1
            points += 3

        elif scored == conceded:
            draws += 1
            points += 1

        else:
            losses += 1

    # تعداد کل مسابقات
    total = len(games)

    # برگرداندن آمار تیم
    return {
        "games": total,
        "gf": gf / total,
        "ga": ga / total,
        "points": points,
        "wins": wins,
        "draws": draws,
        "losses": losses
    }
    
    

def show_stats(team):

    # دریافت آمار تیم
    stats = get_stats(team)

    if stats is None:
        print("اطلاعات مسابقه‌ای برای این تیم وجود ندارد!")
        return

    print("\nنام تیم:", team)
    print("تعداد بازی:", stats["games"])
    print("میانگین گل زده:", round(stats["gf"], 2))
    print("میانگین گل خورده:", round(stats["ga"], 2))
    print("امتیازات:", stats["points"])
    print("تعداد برد:", stats["wins"])
    print("تعداد مساوی:", stats["draws"])
    print("تعداد باخت:", stats["losses"])
    
    
def predict(home, away):

    # دریافت آمار دو تیم
    h = get_stats(home)
    a = get_stats(away)

    if h is None or a is None:
        print("آمار کافی برای پیش‌بینی وجود ندارد!")
        return

    # محاسبه گل مورد انتظار
    home_goals = (h["gf"] + a["ga"]) / 2 + 0.25
    away_goals = (a["gf"] + h["ga"]) / 2

    # محاسبه قدرت دو تیم
    home_strength = h["points"] / h["games"]
    away_strength = a["points"] / a["games"]

    difference = home_strength - away_strength

    # محاسبه احتمال اولیه نتایج
    home_prob = max(10, 35 + difference * 15)
    away_prob = max(10, 35 - difference * 15)
    draw_prob = 30

    # تبدیل احتمال‌ها به درصد
    total = home_prob + away_prob + draw_prob

    home_prob = home_prob / total * 100
    away_prob = away_prob / total * 100
    draw_prob = draw_prob / total * 100

    # ذخیره نتایج پیش‌بینی
    results = {
        home: home_prob,
        "مساوی": draw_prob,
        away: away_prob
    }

    # نمایش اطلاعات
    print("\n========== پیش‌بینی مسابقه ==========")

    print(home, "در برابر", away)

    print("گل مورد انتظار:",
          round(home_goals, 1), "-",
          round(away_goals, 1))

    print("\nاحتمال نتایج:")

    print("احتمال برد میزبان:",
          round(home_prob, 1), "%")

    print("احتمال مساوی:",
          round(draw_prob, 1), "%")

    print("احتمال برد مهمان:",
          round(away_prob, 1), "%")

    # انتخاب نتیجه با بیشترین احتمال
    winner = max(results, key=results.get)

    print("\nنتیجه احتمالی:", winner)

    print("====================================")
    
    

def show_matches():

    # دریافت تمام مسابقات
    cursor.execute("SELECT * FROM matches")

    rows = cursor.fetchall()

    print("\n========== تاریخچه مسابقات ==========")

    for row in rows:

        print(
            row[1], row[3],
            "-",
            row[4], row[2]
        )

    if not rows:
        print("هنوز مسابقه‌ای ثبت نشده است!")

    print("====================================")
    
    
def main():

    while True:

        print("\n===== سیستم پیش‌بینی فوتبال =====")

        print("1. افزودن تیم")
        print("2. ثبت مسابقه قبلی")
        print("3. نمایش آمار تیم")
        print("4. پیش‌بینی مسابقه جدید")
        print("5. نمایش تاریخچه مسابقات")
        print("6. خروج")

        choice = input("\nانتخاب کنید: ")

        if choice == "1":

            name = input("نام تیم: ").strip()

            if name:
                add_team(name)
            else:
                print("نام تیم نمی‌تواند خالی باشد!")

        elif choice == "2":

            home = input("تیم میزبان: ").strip()
            away = input("تیم مهمان: ").strip()

            try:
                hg = int(input("گل میزبان: "))
                ag = int(input("گل مهمان: "))

                add_match(home, away, hg, ag)

            except ValueError:
                print("لطفاً عدد معتبر وارد کنید!")

        elif choice == "3":

            team = input("نام تیم: ").strip()
            show_stats(team)

        elif choice == "4":

            home = input("تیم میزبان: ").strip()
            away = input("تیم مهمان: ").strip()

            if home == away:
                print("دو تیم باید متفاوت باشند!")
            else:
                predict(home, away)

        elif choice == "5":

            show_matches()

        elif choice == "6":

            print("برنامه بسته شد.")
            break

        else:
            print("گزینه نامعتبر است!")


# اجرای برنامه و بستن اتصال دیتابیس
try:
    main()

finally:
    conn.close()