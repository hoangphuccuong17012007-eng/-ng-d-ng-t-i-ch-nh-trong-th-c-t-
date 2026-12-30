import calendar
import hashlib
import hmac
import secrets
from datetime import date, timedelta

import psycopg


def _hash(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        600_000
    ).hex()


def _insert(conn, table, **data):
    columns = ", ".join(data)
    marks = ", ".join(["%s"] * len(data))

    sql = f"""
        INSERT INTO {table} ({columns})
        VALUES ({marks})
        RETURNING id
    """

    return conn.execute(
        sql, tuple(data.values())
    ).fetchone()["id"]


def register(conn, username, password, full_name="", email=""):
    if not username.strip() or len(password) < 8:
        raise ValueError(
            "Tên đăng nhập trống hoặc mật khẩu dưới 8 ký tự"
        )

    salt = secrets.token_hex(16)

    return _insert(
        conn,
        "users",
        username=username.strip(),
        password_hash=_hash(password, salt),
        salt=salt,
        full_name=full_name,
        email=email
    )


def login(conn, username, password):
    row = conn.execute(
        "SELECT * FROM users WHERE username = %s",
        (username.strip(),)
    ).fetchone()

    if row and hmac.compare_digest(
        row["password_hash"],
        _hash(password, row["salt"])
    ):
        return row["id"]

    return None


def add_category(conn, user_id, name, kind):
    return _insert(
        conn,
        "categories",
        user_id=user_id,
        name=name,
        type=kind
    )


def add_account(conn, user_id, name, account_type, initial_balance=0):
    return _insert(
        conn,
        "accounts",
        user_id=user_id,
        name=name,
        account_type=account_type,
        initial_balance=initial_balance
    )


def _check_account(conn, user_id, account_id):
    sql = """
        SELECT 1
        FROM accounts
        WHERE id = %s
        AND user_id = %s
        AND is_active = 1
    """

    if not conn.execute(
        sql, (account_id, user_id)
    ).fetchone():
        raise ValueError("Ví không tồn tại hoặc đã khóa")


def add_transaction(
    conn, user_id, category_id, account_id,
    amount, day=None, note=""
):
    _check_account(conn, user_id, account_id)

    return _insert(
        conn,
        "transactions",
        user_id=user_id,
        category_id=category_id,
        account_id=account_id,
        amount=amount,
        note=note,
        date=day or date.today()
    )


def transfer(conn, user_id, from_id, to_id, amount, note=""):
    _check_account(conn, user_id, from_id)
    _check_account(conn, user_id, to_id)

    return _insert(
        conn,
        "transfers",
        user_id=user_id,
        from_account_id=from_id,
        to_account_id=to_id,
        amount=amount,
        note=note,
        transfer_date=date.today()
    )


def set_budget(conn, user_id, category_id, month, limit_amount):
    sql = """
        SELECT 1
        FROM categories
        WHERE id = %s
        AND user_id = %s
        AND type = 'expense'
    """

    if not conn.execute(
        sql, (category_id, user_id)
    ).fetchone():
        raise ValueError(
            "Ngân sách chỉ áp dụng cho danh mục chi"
        )

    conn.execute(
        """
        INSERT INTO budgets
            (user_id, category_id, month, limit_amount)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (user_id, category_id, month)
        DO UPDATE SET limit_amount = EXCLUDED.limit_amount
        """,
        (user_id, category_id, month, limit_amount)
    )


def add_goal(conn, user_id, name, target, deadline):
    return _insert(
        conn,
        "savings_goals",
        user_id=user_id,
        name=name,
        target_amount=target,
        deadline=deadline
    )


def contribute(conn, user_id, goal_id, from_id, savings_id, amount):
    with conn.transaction():
        cur = conn.execute(
            """
            UPDATE savings_goals
            SET saved_amount = saved_amount + %s
            WHERE id = %s AND user_id = %s
            """,
            (amount, goal_id, user_id)
        )

        if cur.rowcount != 1:
            raise ValueError("Không tìm thấy mục tiêu")

        transfer(
            conn,
            user_id,
            from_id,
            savings_id,
            amount,
            "Gửi tiết kiệm"
        )


def _check_kind(conn, user_id, category_id, kind):
    sql = """
        SELECT 1
        FROM categories
        WHERE id = %s
        AND user_id = %s
        AND type = %s
    """

    if not conn.execute(
        sql, (category_id, user_id, kind)
    ).fetchone():
        raise ValueError("Sai loại danh mục")


def add_debt(
    conn, user_id, person, direction,
    amount, due_date, account_id, category_id
):
    with conn.transaction():
        _check_kind(
            conn,
            user_id,
            category_id,
            "expense" if direction == "lend" else "income"
        )

        add_transaction(
            conn,
            user_id,
            category_id,
            account_id,
            amount,
            note=person
        )

        return _insert(
            conn,
            "debts",
            user_id=user_id,
            person=person,
            direction=direction,
            amount=amount,
            due_date=due_date
        )


def pay_debt(
    conn, user_id, debt_id,
    amount, account_id, category_id
):
    if amount <= 0:
        raise ValueError("Số tiền phải lớn hơn 0")

    debt = conn.execute(
        """
        SELECT *
        FROM debts
        WHERE id = %s AND user_id = %s
        """,
        (debt_id, user_id)
    ).fetchone()

    if not debt:
        raise ValueError("Không tìm thấy khoản nợ")

    with conn.transaction():
        _check_kind(
            conn,
            user_id,
            category_id,
            "income" if debt["direction"] == "lend" else "expense"
        )

        conn.execute(
            """
            UPDATE debts
            SET paid_amount = paid_amount + %s
            WHERE id = %s
            """,
            (amount, debt_id)
        )

        add_transaction(
            conn,
            user_id,
            category_id,
            account_id,
            amount,
            note=debt["person"]
        )


def add_recurring(
    conn, user_id, category_id, account_id,
    amount, frequency, start, end=None
):
    _check_account(conn, user_id, account_id)

    return _insert(
        conn,
        "recurring_transactions",
        user_id=user_id,
        category_id=category_id,
        account_id=account_id,
        amount=amount,
        frequency=frequency,
        start_date=start,
        end_date=end
    )


def _occurrence(start, frequency, n):
    if frequency in ("daily", "weekly"):
        return start + timedelta(
            days=n * (1 if frequency == "daily" else 7)
        )

    months = start.month - 1 + n * (
        1 if frequency == "monthly" else 12
    )

    year = start.year + months // 12
    month = months % 12 + 1

    return date(
        year,
        month,
        min(start.day, calendar.monthrange(year, month)[1])
    )


def run_recurring(conn, user_id, today=None):
    today = today or date.today()
    failed = []

    rows = conn.execute(
        """
        SELECT *
        FROM recurring_transactions
        WHERE user_id = %s AND is_active = 1
        ORDER BY id
        FOR UPDATE
        """,
        (user_id,)
    ).fetchall()

    for row in rows:
        start = row["start_date"]
        end = row["end_date"] or today
        count = row["run_count"]

        while True:
            due = _occurrence(
                start,
                row["frequency"],
                count
            )

            if due > min(today, end):
                break

            try:
                with conn.transaction():
                    add_transaction(
                        conn,
                        user_id,
                        row["category_id"],
                        row["account_id"],
                        row["amount"],
                        due,
                        row["note"]
                    )

                    conn.execute(
                        """
                        UPDATE recurring_transactions
                        SET run_count = %s
                        WHERE id = %s
                        """,
                        (count + 1, row["id"])
                    )

            except (psycopg.errors.RaiseException, ValueError) as error:
                failed.append(
                    (row["id"], str(error).splitlines()[0])
                )
                break

            count += 1

    return failed


def add_attachment(
    conn, user_id, transaction_id,
    file_path, file_name
):
    sql = """
        SELECT 1
        FROM transactions
        WHERE id = %s AND user_id = %s
    """

    if not conn.execute(
        sql, (transaction_id, user_id)
    ).fetchone():
        raise ValueError("Không tìm thấy giao dịch")

    return _insert(
        conn,
        "transaction_attachments",
        transaction_id=transaction_id,
        file_path=file_path,
        file_name=file_name
    )
