from datetime import date

from . import services as s
from .connection import get_connection, init_db


def seed(url=None):
    init_db(url)

    today = date.today()

    with get_connection(url) as conn:
        if conn.execute(
            "SELECT 1 FROM users WHERE username = %s",
            ("demo",)
        ).fetchone():
            return False

        user = s.register(conn, "demo", "demo12345")

        salary = s.add_category(conn, user, "Lương", "income")
        food = s.add_category(conn, user, "Ăn uống", "expense")

        cash = s.add_account(conn, user, "Tiền mặt", "cash", 500_000)
        bank = s.add_account(conn, user, "Tiết kiệm", "bank")

        s.add_transaction(conn, user, salary, cash, 12_000_000)
        s.add_transaction(conn, user, food, cash, 85_000)

        s.set_budget(
            conn,
            user,
            food,
            today.strftime("%Y-%m"),
            3_000_000
        )

        goal = s.add_goal(
            conn,
            user,
            "Mua laptop",
            20_000_000,
            date(today.year + 1, 12, 31)
        )

        s.contribute(conn, user, goal, cash, bank, 2_000_000)

    return True


if __name__ == "__main__":
    print(
        "Đã tạo dữ liệu mẫu"
        if seed()
        else "Dữ liệu mẫu đã tồn tại"
    )
