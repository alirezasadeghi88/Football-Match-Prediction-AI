
import pandas as pd
import sqlite3

# اتصال به دیتابیس
conn = sqlite3.connect("football.db")
cursor = conn.cursor()


# -------------------------------
# 1. ساخت جدول ها
# -------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS teams (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS matches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    home_team TEXT,
    away_team TEXT,
    home_goals INTEGER,
    away_goals INTEGER,
    result TEXT
)
""")

conn.commit()


# -------------------------------
# 2. خواندن دیتاست
# -------------------------------

def import_data():

    df = pd.read_csv("E0.csv")

    # فقط مسابقاتی که نتیجه نهایی دارند
    df = df.dropna(
        subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"]
    )

    # اضافه کردن تیم ها
    teams = set(df["HomeTeam"]) | set(df["AwayTeam"])

    for team in teams:

        cursor.execute(
            "INSERT OR IGNORE INTO teams (name) VALUES (?)",
            (team,)
        )

    # اضافه کردن مسابقات
    for _, row in df.iterrows():

        cursor.execute("""
            INSERT INTO matches
            (home_team, away_team, home_goals, away_goals, result)
            VALUES (?, ?, ?, ?, ?)
        """, (
            row["HomeTeam"],
            row["AwayTeam"],
            int(row["FTHG"]),
            int(row["FTAG"]),
            row.get("FTR", "")
        ))

    conn.commit()

    print("دیتاست با موفقیت وارد شد!")


# -------------------------------
# 3. محاسبه آمار تیم
# -------------------------------

def get_stats(team):

    cursor.execute("""
        SELECT home_team, away_team, home_goals, away_goals
        FROM matches
        WHERE home_team = ? OR away_team = ?
    """, (team, team))

    games = cursor.fetchall()

    if not games:
        return None

    gf = 0
    ga = 0
    points = 0
    wins = 0
    draws = 0
    losses = 0

    for home, away, hg, ag in games:

        if home == team:
            scored = hg
            conceded = ag

        else:
            scored = ag
            conceded = hg

        gf += scored
        ga += conceded

        if scored > conceded:
            wins += 1
            points += 3

        elif scored == conceded:
            draws += 1
            points += 1

        else:
            losses += 1

    total = len(games)

    return {
        "games": total,
        "gf": round(gf / total, 2),
        "ga": round(ga / total, 2),
        "points": points,
        "wins": wins,
        "draws": draws,
        "losses": losses
    }


# -------------------------------
# 4. نمایش آمار تیم
# -------------------------------

def show_stats(team):

    stats = get_stats(team)

    if stats is None:
        print("اطلاعاتی برای این تیم وجود ندارد!")
        return

    print("\nنام تیم:", team)
    print("تعداد بازی:", stats["games"])
    print("میانگین گل زده:", stats["gf"])
    print("میانگین گل خورده:", stats["ga"])
    print("امتیاز:", stats["points"])
    print("برد:", stats["wins"])
    print("مساوی:", stats["draws"])
    print("باخت:", stats["losses"])


# -------------------------------
# 5. جدول رده بندی
# -------------------------------

def show_table():

    cursor.execute("SELECT name FROM teams")
    teams = cursor.fetchall()

    table = []

    for item in teams:

        team = item[0]
        stats = get_stats(team)

        if stats is None:
            continue

        goal_difference = (
            stats["gf"] * stats["games"]
            - stats["ga"] * stats["games"]
        )

        table.append([
            team,
            stats["games"],
            stats["wins"],
            stats["draws"],
            stats["losses"],
            goal_difference,
            stats["points"]
        ])

    table.sort(
        key=lambda x: (x[6], x[5]),
        reverse=True
    )

    print("\n========== جدول لیگ ==========")

    for i, row in enumerate(table, 1):

        print(
            i, row[0],
            "| بازی:", row[1],
            "| برد:", row[2],
            "| مساوی:", row[3],
            "| باخت:", row[4],
            "| تفاضل:", row[5],
            "| امتیاز:", row[6]
        )


# -------------------------------
# 6. پیش بینی مسابقه
# -------------------------------

def predict(home, away):

    h = get_stats(home)
    a = get_stats(away)

    if h is None or a is None:
        print("اطلاعات کافی وجود ندارد!")
        return

    home_goals = (h["gf"] + a["ga"]) / 2
    away_goals = (a["gf"] + h["ga"]) / 2

    print("\n========== پیش بینی ==========")

    print(home, "در برابر", away)

    print(
        "گل مورد انتظار:",
        round(home_goals, 1),
        "-",
        round(away_goals, 1)
    )

    if home_goals > away_goals:
        print("نتیجه احتمالی: برد میزبان")

    elif away_goals > home_goals:
        print("نتیجه احتمالی: برد مهمان")

    else:
        print("نتیجه احتمالی: مساوی")


# -------------------------------
# 7. نمایش تاریخچه مسابقات
# -------------------------------

def show_matches():

    cursor.execute("""
        SELECT home_team, away_team, home_goals, away_goals
        FROM matches
    """)

    games = cursor.fetchall()

    print("\n========== مسابقات ==========")

    for home, away, hg, ag in games:

        print(home, hg, "-", ag, away)

    if not games:
        print("مسابقه ای وجود ندارد!")


# -------------------------------
# 8. منوی اصلی
# -------------------------------

def main():

    while True:

        print("\n===== Football Analysis System =====")

        print("1. وارد کردن دیتاست")
        print("2. نمایش آمار تیم")
        print("3. نمایش جدول لیگ")
        print("4. پیش بینی مسابقه")
        print("5. تاریخچه مسابقات")
        print("6. خروج")

        choice = input("انتخاب کنید: ")

        if choice == "1":

            import_data()

        elif choice == "2":

            team = input("نام تیم: ")
            show_stats(team)

        elif choice == "3":

            show_table()

        elif choice == "4":

            home = input("تیم میزبان: ")
            away = input("تیم مهمان: ")

            if home == away:
                print("تیم ها باید متفاوت باشند!")
            else:
                predict(home, away)

        elif choice == "5":

            show_matches()

        elif choice == "6":

            print("برنامه بسته شد.")
            break

        else:

            print("گزینه نامعتبر است!")


# اجرای برنامه

try:
    main()

finally:
    conn.close()

