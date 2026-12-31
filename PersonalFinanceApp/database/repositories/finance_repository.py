"""
Finance Repository
------------------
Quản lý truy vấn và thao tác dữ liệu PostgreSQL.

Sử dụng:
- psycopg 3
- PostgreSQL
- Database connection từ database.connection

Quy ước:
- Tất cả truy vấn đều nhận conn và user_id.
- Không commit thủ công trong Repository.
- Transaction được quản lý bởi get_connection()
  hoặc conn.transaction().
"""


# =========================================================
# 1. CAC HAM HO TRO
# =========================================================

def _fetch_one(conn, query, params=()):
    """Trả về một bản ghi dạng Dictionary."""

    row = conn.execute(query, params).fetchone()

    return dict(row) if row is not None else None


def _fetch_all(conn, query, params=()):
    """Trả về danh sách bản ghi dạng Dictionary."""

    rows = conn.execute(query, params).fetchall()

    return [dict(row) for row in rows]


def _validate_amount(amount):
    """Kiểm tra số tiền phải là số nguyên dương."""

    if isinstance(amount, bool) or not isinstance(amount, int):
        raise ValueError("Số tiền phải là số nguyên.")

    if amount <= 0:
        raise ValueError("Số tiền phải lớn hơn 0.")


def _validate_user(user_id):
    """Kiểm tra mã người dùng."""

    if (
        isinstance(user_id, bool)
        or not isinstance(user_id, int)
        or user_id <= 0
    ):
        raise ValueError("User ID không hợp lệ.")


# =========================================================
# 2. USERS - QUAN LY NGUOI DUNG
# =========================================================

def create_user(
    conn,
    username,
    password_hash,
    salt,
    full_name="",
    email=""
):
    """Tạo tài khoản người dùng mới."""

    if not isinstance(username, str) or not username.strip():
        raise ValueError("Tên đăng nhập không được để trống.")

    if not password_hash or not salt:
        raise ValueError("Thiếu thông tin bảo mật mật khẩu.")

    query = """
        INSERT INTO users (
            username,
            password_hash,
            salt,
            full_name,
            email
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (
            username.strip(),
            password_hash,
            salt,
            full_name,
            email
        )
    )

    return row["id"]


def get_user_by_id(conn, user_id):
    """Lấy thông tin người dùng theo ID."""

    _validate_user(user_id)

    query = """
        SELECT
            id,
            username,
            full_name,
            email,
            created_at
        FROM users
        WHERE id = %s
    """

    return _fetch_one(conn, query, (user_id,))


def get_user_by_username(conn, username):
    """Lấy thông tin người dùng theo tên đăng nhập."""

    query = """
        SELECT
            id,
            username,
            password_hash,
            salt,
            full_name,
            email,
            created_at
        FROM users
        WHERE username = %s
    """

    return _fetch_one(conn, query, (username,))


# =========================================================
# 3. CATEGORIES - QUAN LY DANH MUC
# =========================================================

def create_category(
    conn,
    user_id,
    name,
    category_type,
    icon="",
    color=""
):
    """Thêm danh mục thu nhập hoặc chi tiêu."""

    _validate_user(user_id)

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Tên danh mục không được để trống.")

    if category_type not in ("income", "expense"):
        raise ValueError("Loại danh mục không hợp lệ.")

    query = """
        INSERT INTO categories (
            user_id,
            name,
            type,
            icon,
            color
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (
            user_id,
            name.strip(),
            category_type,
            icon,
            color
        )
    )

    return row["id"]


def get_categories(conn, user_id, category_type=None):
    """Lấy danh sách danh mục của người dùng.

    Schema hiện tại không có cột is_active
    trong bảng categories nên không lọc theo trạng thái này.
    """

    _validate_user(user_id)

    query = """
        SELECT
            id,
            name,
            type,
            icon,
            color
        FROM categories
        WHERE user_id = %s
    """

    params = [user_id]

    if category_type is not None:

        if category_type not in ("income", "expense"):
            raise ValueError("Loại danh mục không hợp lệ.")

        query += " AND type = %s"
        params.append(category_type)

    query += " ORDER BY name"

    return _fetch_all(conn, query, tuple(params))


def update_category(
    conn,
    user_id,
    category_id,
    name=None,
    icon=None,
    color=None
):
    """Cập nhật thông tin danh mục."""

    fields = {
        "name": name,
        "icon": icon,
        "color": color
    }

    updates = []
    params = []

    for field, value in fields.items():

        if value is not None:

            if field == "name" and (
                not isinstance(value, str) or not value.strip()
            ):
                raise ValueError("Tên danh mục không hợp lệ.")

            updates.append(f"{field} = %s")
            params.append(value.strip() if field == "name" else value)

    if not updates:
        raise ValueError("Không có thông tin cần cập nhật.")

    query = f"""
        UPDATE categories
        SET {", ".join(updates)}
        WHERE id = %s AND user_id = %s
        RETURNING id
    """

    params.extend([category_id, user_id])

    row = _fetch_one(conn, query, tuple(params))

    return row is not None


# =========================================================
# 4. ACCOUNTS - QUAN LY TAI KHOAN
# =========================================================

def create_account(
    conn,
    user_id,
    name,
    account_type,
    initial_balance=0,
    currency="VND"
):
    """Tạo tài khoản tiền mặt, ngân hàng hoặc ví điện tử."""

    _validate_user(user_id)

    valid_types = ("cash", "bank", "ewallet", "other")

    if account_type not in valid_types:
        raise ValueError("Loại tài khoản không hợp lệ.")

    if (
        isinstance(initial_balance, bool)
        or not isinstance(initial_balance, int)
        or initial_balance < 0
    ):
        raise ValueError("Số dư ban đầu không hợp lệ.")

    if currency != "VND":
        raise ValueError("Ứng dụng hiện chỉ hỗ trợ VND.")

    query = """
        INSERT INTO accounts (
            user_id,
            name,
            account_type,
            initial_balance,
            currency
        )
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (
            user_id,
            name,
            account_type,
            initial_balance,
            currency
        )
    )

    return row["id"]


def get_accounts(conn, user_id, active_only=True):
    """Lấy danh sách tài khoản của người dùng."""

    _validate_user(user_id)

    query = """
        SELECT
            id,
            name,
            account_type,
            initial_balance,
            currency,
            is_active,
            created_at
        FROM accounts
        WHERE user_id = %s
    """

    params = [user_id]

    if active_only:
        query += " AND is_active = 1"

    query += " ORDER BY id"

    return _fetch_all(conn, query, tuple(params))


def get_account_balances(conn, user_id):
    """Lấy số dư hiện tại từ view v_account_balance."""

    _validate_user(user_id)

    query = """
        SELECT
            account_id,
            name,
            account_type,
            currency,
            balance
        FROM v_account_balance
        WHERE user_id = %s
        ORDER BY account_id
    """

    return _fetch_all(conn, query, (user_id,))


def update_account(
    conn,
    user_id,
    account_id,
    name=None,
    account_type=None,
    initial_balance=None
):
    """Cập nhật thông tin tài khoản."""

    fields = {}

    if name is not None:
        if not name.strip():
            raise ValueError("Tên tài khoản không được để trống.")
        fields["name"] = name.strip()

    if account_type is not None:

        if account_type not in ("cash", "bank", "ewallet", "other"):
            raise ValueError("Loại tài khoản không hợp lệ.")

        fields["account_type"] = account_type

    if initial_balance is not None:

        if (
            isinstance(initial_balance, bool)
            or not isinstance(initial_balance, int)
            or initial_balance < 0
        ):
            raise ValueError("Số dư ban đầu không hợp lệ.")

        fields["initial_balance"] = initial_balance

    if not fields:
        raise ValueError("Không có thông tin cần cập nhật.")

    assignments = []
    params = []

    for field, value in fields.items():
        assignments.append(f"{field} = %s")
        params.append(value)

    query = f"""
        UPDATE accounts
        SET {", ".join(assignments)}
        WHERE id = %s AND user_id = %s
        RETURNING id
    """

    params.extend([account_id, user_id])

    return _fetch_one(conn, query, tuple(params)) is not None


def deactivate_account(conn, user_id, account_id):
    """Ngừng sử dụng tài khoản."""

    query = """
        UPDATE accounts
        SET is_active = 0
        WHERE id = %s AND user_id = %s
        RETURNING id
    """

    return _fetch_one(
        conn,
        query,
        (account_id, user_id)
    ) is not None


# =========================================================
# 5. TRANSACTIONS - QUAN LY GIAO DICH
# =========================================================

def create_transaction(
    conn,
    user_id,
    category_id,
    account_id,
    amount,
    transaction_date,
    note=""
):
    """Thêm giao dịch thu nhập hoặc chi tiêu."""

    _validate_user(user_id)
    _validate_amount(amount)

    query = """
        INSERT INTO transactions (
            user_id,
            category_id,
            account_id,
            amount,
            date,
            note
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (
            user_id,
            category_id,
            account_id,
            amount,
            transaction_date,
            note
        )
    )

    return row["id"]


def get_transaction_by_id(conn, user_id, transaction_id):
    """Lấy một giao dịch theo ID."""

    query = """
        SELECT
            t.id,
            t.user_id,
            t.category_id,
            c.name AS category_name,
            c.type AS category_type,
            t.account_id,
            a.name AS account_name,
            t.amount,
            t.date AS transaction_date,
            t.note,
            t.created_at,
            t.updated_at
        FROM transactions t
        JOIN categories c
            ON c.id = t.category_id
        JOIN accounts a
            ON a.id = t.account_id
        WHERE t.id = %s
          AND t.user_id = %s
    """

    return _fetch_one(
        conn,
        query,
        (transaction_id, user_id)
    )


def get_transactions(
    conn,
    user_id,
    start_date=None,
    end_date=None,
    category_id=None,
    account_id=None,
    category_type=None,
    keyword=None,
    limit=100,
    offset=0
):
    """Lấy và lọc danh sách giao dịch."""

    _validate_user(user_id)

    if limit <= 0 or offset < 0:
        raise ValueError("Limit hoặc offset không hợp lệ.")

    query = """
        SELECT
            t.id AS transaction_id,
            t.account_id,
            a.name AS account_name,
            t.category_id,
            c.name AS category_name,
            c.type AS category_type,
            t.amount,
            t.date AS transaction_date,
            t.note,
            t.created_at,
            t.updated_at
        FROM transactions t
        JOIN accounts a
            ON a.id = t.account_id
        JOIN categories c
            ON c.id = t.category_id
        WHERE t.user_id = %s
    """

    params = [user_id]

    if start_date is not None:
        query += " AND t.date >= %s"
        params.append(start_date)

    if end_date is not None:
        query += " AND t.date <= %s"
        params.append(end_date)

    if category_id is not None:
        query += " AND t.category_id = %s"
        params.append(category_id)

    if account_id is not None:
        query += " AND t.account_id = %s"
        params.append(account_id)

    if category_type is not None:

        if category_type not in ("income", "expense"):
            raise ValueError("Loại giao dịch không hợp lệ.")

        query += " AND c.type = %s"
        params.append(category_type)

    if keyword:
        query += """
            AND (
                t.note ILIKE %s
                OR c.name ILIKE %s
                OR a.name ILIKE %s
            )
        """

        pattern = f"%{keyword}%"
        params.extend([pattern, pattern, pattern])

    query += """
        ORDER BY t.date DESC, t.id DESC
        LIMIT %s OFFSET %s
    """

    params.extend([limit, offset])

    return _fetch_all(conn, query, tuple(params))


def update_transaction(
    conn,
    user_id,
    transaction_id,
    category_id=None,
    account_id=None,
    amount=None,
    transaction_date=None,
    note=None
):
    """Cập nhật giao dịch."""

    fields = {
        "category_id": category_id,
        "account_id": account_id,
        "amount": amount,
        "date": transaction_date,
        "note": note
    }

    updates = []
    params = []

    for field, value in fields.items():

        if value is not None:

            if field == "amount":
                _validate_amount(value)

            updates.append(f"{field} = %s")
            params.append(value)

    if not updates:
        raise ValueError("Không có thông tin cần cập nhật.")

    updates.append("updated_at = CURRENT_TIMESTAMP")

    query = f"""
        UPDATE transactions
        SET {", ".join(updates)}
        WHERE id = %s
          AND user_id = %s
        RETURNING id
    """

    params.extend([transaction_id, user_id])

    return _fetch_one(
        conn,
        query,
        tuple(params)
    ) is not None


def delete_transaction(conn, user_id, transaction_id):
    """Xóa giao dịch của người dùng."""

    query = """
        DELETE FROM transactions
        WHERE id = %s
          AND user_id = %s
        RETURNING id
    """

    return _fetch_one(
        conn,
        query,
        (transaction_id, user_id)
    ) is not None


# =========================================================
# 6. TRANSFERS - CHUYEN TIEN
# =========================================================

def create_transfer(
    conn,
    user_id,
    from_account_id,
    to_account_id,
    amount,
    transfer_date,
    note=""
):
    """Chuyển tiền giữa hai tài khoản."""

    _validate_user(user_id)
    _validate_amount(amount)

    if from_account_id == to_account_id:
        raise ValueError("Hai tài khoản phải khác nhau.")

    query = """
        INSERT INTO transfers (
            user_id,
            from_account_id,
            to_account_id,
            amount,
            transfer_date,
            note
        )
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (
            user_id,
            from_account_id,
            to_account_id,
            amount,
            transfer_date,
            note
        )
    )

    return row["id"]


def get_transfers(
    conn,
    user_id,
    start_date=None,
    end_date=None
):
    """Lấy lịch sử chuyển tiền."""

    query = """
        SELECT
            t.id,
            t.from_account_id,
            a1.name AS from_account,
            t.to_account_id,
            a2.name AS to_account,
            t.amount,
            t.transfer_date,
            t.note
        FROM transfers t
        JOIN accounts a1 ON a1.id = t.from_account_id
        JOIN accounts a2 ON a2.id = t.to_account_id
        WHERE t.user_id = %s
    """

    params = [user_id]

    if start_date is not None:
        query += " AND t.transfer_date >= %s"
        params.append(start_date)

    if end_date is not None:
        query += " AND t.transfer_date <= %s"
        params.append(end_date)

    query += " ORDER BY t.transfer_date DESC, t.id DESC"

    return _fetch_all(conn, query, tuple(params))


# =========================================================
# 7. BUDGETS - QUAN LY NGAN SACH
# =========================================================

def create_budget(
    conn,
    user_id,
    category_id,
    month,
    limit_amount
):
    """Tạo hoặc cập nhật ngân sách.

    Chỉ cho phép sử dụng danh mục chi tiêu.
    """

    _validate_user(user_id)
    _validate_amount(limit_amount)

    category = _fetch_one(
        conn,
        """
        SELECT id
        FROM categories
        WHERE id = %s
          AND user_id = %s
          AND type = 'expense'
        """,
        (category_id, user_id)
    )

    if category is None:
        raise ValueError("Danh mục chi tiêu không hợp lệ.")

    query = """
        INSERT INTO budgets (
            user_id,
            category_id,
            month,
            limit_amount
        )
        VALUES (%s, %s, %s, %s)

        ON CONFLICT (user_id, category_id, month)
        DO UPDATE SET
            limit_amount = EXCLUDED.limit_amount

        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (user_id, category_id, month, limit_amount)
    )

    return row["id"]


def get_budgets(conn, user_id, month=None):
    """Lấy danh sách ngân sách."""

    query = """
        SELECT
            b.id,
            b.category_id,
            c.name AS category_name,
            b.month,
            b.limit_amount
        FROM budgets b
        JOIN categories c
            ON c.id = b.category_id
        WHERE b.user_id = %s
    """

    params = [user_id]

    if month is not None:
        query += " AND b.month = %s"
        params.append(month)

    query += " ORDER BY b.month DESC, c.name"

    return _fetch_all(conn, query, tuple(params))


def get_budget_status(conn, user_id, month=None):
    """Lấy trạng thái ngân sách từ view v_budget_status."""

    query = """
        SELECT
            category,
            month,
            limit_amount,
            spent,
            status,
            limit_amount - spent AS remaining
        FROM v_budget_status
        WHERE user_id = %s
    """

    params = [user_id]

    if month is not None:
        query += " AND month = %s"
        params.append(month)

    query += " ORDER BY month DESC, category"

    return _fetch_all(conn, query, tuple(params))


# =========================================================
# 8. SAVINGS GOALS - MUC TIEU TIET KIEM
# =========================================================

def create_savings_goal(
    conn,
    user_id,
    name,
    target_amount,
    deadline
):
    """Tạo mục tiêu tiết kiệm."""

    _validate_user(user_id)
    _validate_amount(target_amount)

    if not isinstance(name, str) or not name.strip():
        raise ValueError("Tên mục tiêu không được để trống.")

    query = """
        INSERT INTO savings_goals (
            user_id,
            name,
            target_amount,
            deadline
        )
        VALUES (%s, %s, %s, %s)
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (user_id, name.strip(), target_amount, deadline)
    )

    return row["id"]


def get_savings_goals(conn, user_id):
    """Lấy danh sách mục tiêu tiết kiệm."""

    query = """
        SELECT
            id,
            name,
            target_amount,
            saved_amount,
            target_amount - saved_amount AS remaining_amount,
            ROUND(
                saved_amount::NUMERIC * 100
                / NULLIF(target_amount, 0),
                2
            ) AS progress,
            deadline,
            created_at
        FROM savings_goals
        WHERE user_id = %s
        ORDER BY deadline
    """

    return _fetch_all(conn, query, (user_id,))


def add_savings_contribution(
    conn,
    user_id,
    goal_id,
    from_account_id,
    to_account_id,
    amount,
    contribution_date,
    note=""
):
    """Đóng góp tiết kiệm và ghi nhận chuyển tiền.

    Schema hiện tại chưa có bảng savings_contributions.
    Vì vậy:
    - saved_amount được cập nhật trong savings_goals.
    - Dòng tiền được ghi nhận trong transfers.
    - Hai thao tác nằm trong cùng transaction.
    """

    _validate_user(user_id)
    _validate_amount(amount)

    if from_account_id == to_account_id:
        raise ValueError("Hai tài khoản phải khác nhau.")

    with conn.transaction():

        goal = _fetch_one(
            conn,
            """
            UPDATE savings_goals
            SET saved_amount = saved_amount + %s
            WHERE id = %s
              AND user_id = %s
              AND saved_amount + %s <= target_amount
            RETURNING id
            """,
            (amount, goal_id, user_id, amount)
        )

        if goal is None:
            raise ValueError(
                "Không tìm thấy mục tiêu hoặc khoản đóng góp vượt mục tiêu."
            )

        transfer_id = create_transfer(
            conn,
            user_id,
            from_account_id,
            to_account_id,
            amount,
            contribution_date,
            note or "Đóng góp mục tiêu tiết kiệm"
        )

    return transfer_id


# =========================================================
# 9. DEBTS - QUAN LY CONG NO
# =========================================================

def create_debt(
    conn,
    user_id,
    person,
    direction,
    amount,
    due_date,
    note="",
    paid_amount=0
):
    """Tạo khoản vay hoặc khoản cho vay."""

    _validate_user(user_id)
    _validate_amount(amount)

    if direction not in ("lend", "borrow"):
        raise ValueError("Loại công nợ không hợp lệ.")

    if (
        isinstance(paid_amount, bool)
        or not isinstance(paid_amount, int)
        or paid_amount < 0
        or paid_amount > amount
    ):
        raise ValueError("Số tiền đã thanh toán không hợp lệ.")

    if not person or not person.strip():
        raise ValueError("Tên người liên quan không được để trống.")

    query = """
        INSERT INTO debts (
            user_id,
            person,
            direction,
            amount,
            paid_amount,
            due_date,
            note
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (
            user_id,
            person.strip(),
            direction,
            amount,
            paid_amount,
            due_date,
            note
        )
    )

    return row["id"]


def get_debts(conn, user_id, direction=None):
    """Lấy danh sách công nợ."""

    query = """
        SELECT
            id,
            person,
            direction,
            amount,
            paid_amount,
            amount - paid_amount AS remaining_amount,
            due_date,
            note,
            created_at
        FROM debts
        WHERE user_id = %s
    """

    params = [user_id]

    if direction is not None:

        if direction not in ("lend", "borrow"):
            raise ValueError("Loại công nợ không hợp lệ.")

        query += " AND direction = %s"
        params.append(direction)

    query += " ORDER BY due_date"

    return _fetch_all(conn, query, tuple(params))


def update_debt_payment(
    conn,
    user_id,
    debt_id,
    new_paid_amount
):
    """Cập nhật tổng số tiền đã thanh toán."""

    if (
        isinstance(new_paid_amount, bool)
        or not isinstance(new_paid_amount, int)
        or new_paid_amount < 0
    ):
        raise ValueError("Số tiền thanh toán không hợp lệ.")

    query = """
        UPDATE debts
        SET paid_amount = %s
        WHERE id = %s
          AND user_id = %s
          AND %s <= amount
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (
            new_paid_amount,
            debt_id,
            user_id,
            new_paid_amount
        )
    )

    if row is None:
        raise ValueError(
            "Khoản nợ không tồn tại hoặc số tiền không hợp lệ."
        )

    return True


# =========================================================
# 10. RECURRING TRANSACTIONS - GIAO DICH DINH KY
# =========================================================

def create_recurring_transaction(
    conn,
    user_id,
    category_id,
    account_id,
    amount,
    frequency,
    start_date,
    end_date=None,
    note=""
):
    """Tạo giao dịch định kỳ."""

    _validate_user(user_id)
    _validate_amount(amount)

    valid_frequencies = (
        "daily",
        "weekly",
        "monthly",
        "yearly"
    )

    if frequency not in valid_frequencies:
        raise ValueError("Tần suất giao dịch không hợp lệ.")

    query = """
        INSERT INTO recurring_transactions (
            user_id,
            category_id,
            account_id,
            amount,
            frequency,
            start_date,
            end_date,
            note
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (
            user_id,
            category_id,
            account_id,
            amount,
            frequency,
            start_date,
            end_date,
            note
        )
    )

    return row["id"]


def get_recurring_transactions(conn, user_id, active_only=True):
    """Lấy danh sách giao dịch định kỳ."""

    query = """
        SELECT
            r.id,
            r.category_id,
            c.name AS category_name,
            c.type AS category_type,
            r.account_id,
            a.name AS account_name,
            r.amount,
            r.frequency,
            r.start_date,
            r.end_date,
            r.run_count,
            r.note,
            r.is_active
        FROM recurring_transactions r
        JOIN categories c
            ON c.id = r.category_id
        JOIN accounts a
            ON a.id = r.account_id
        WHERE r.user_id = %s
    """

    params = [user_id]

    if active_only:
        query += " AND r.is_active = 1"

    query += " ORDER BY r.start_date DESC"

    return _fetch_all(conn, query, tuple(params))


def deactivate_recurring_transaction(conn, user_id, recurring_id):
    """Ngừng giao dịch định kỳ."""

    query = """
        UPDATE recurring_transactions
        SET is_active = 0
        WHERE id = %s
          AND user_id = %s
        RETURNING id
    """

    return _fetch_one(
        conn,
        query,
        (recurring_id, user_id)
    ) is not None


# =========================================================
# 11. TRANSACTION ATTACHMENTS - FILE DINH KEM
# =========================================================

def add_transaction_attachment(
    conn,
    user_id,
    transaction_id,
    file_path,
    file_name
):
    """Thêm file đính kèm cho giao dịch."""

    query = """
        INSERT INTO transaction_attachments (
            transaction_id,
            file_path,
            file_name
        )
        SELECT
            id,
            %s,
            %s
        FROM transactions
        WHERE id = %s
          AND user_id = %s
        RETURNING id
    """

    row = _fetch_one(
        conn,
        query,
        (
            file_path,
            file_name,
            transaction_id,
            user_id
        )
    )

    if row is None:
        raise ValueError("Giao dịch không tồn tại.")

    return row["id"]


def get_transaction_attachments(conn, user_id, transaction_id):
    """Lấy danh sách file đính kèm của giao dịch."""

    query = """
        SELECT
            a.id,
            a.transaction_id,
            a.file_path,
            a.file_name,
            a.created_at
        FROM transaction_attachments a
        JOIN transactions t
            ON t.id = a.transaction_id
        WHERE a.transaction_id = %s
          AND t.user_id = %s
        ORDER BY a.created_at DESC
    """

    return _fetch_all(
        conn,
        query,
        (transaction_id, user_id)
    )


def delete_transaction_attachment(conn, user_id, attachment_id):
    """Xóa file đính kèm thuộc giao dịch của người dùng."""

    query = """
        DELETE FROM transaction_attachments a
        USING transactions t
        WHERE a.id = %s
          AND a.transaction_id = t.id
          AND t.user_id = %s
        RETURNING a.id
    """

    return _fetch_one(
        conn,
        query,
        (attachment_id, user_id)
    ) is not None


# =========================================================
# 12. FINANCIAL STATISTICS - THONG KE TAI CHINH
# =========================================================

def get_income_expense_summary(
    conn,
    user_id,
    start_date=None,
    end_date=None
):
    """Tính tổng thu nhập, chi tiêu và chênh lệch."""

    _validate_user(user_id)

    query = """
        SELECT
            COALESCE(
                SUM(
                    CASE
                        WHEN c.type = 'income'
                        THEN t.amount
                        ELSE 0
                    END
                ), 0
            ) AS total_income,

            COALESCE(
                SUM(
                    CASE
                        WHEN c.type = 'expense'
                        THEN t.amount
                        ELSE 0
                    END
                ), 0
            ) AS total_expense

        FROM transactions t
        JOIN categories c
            ON c.id = t.category_id

        WHERE t.user_id = %s
    """

    params = [user_id]

    if start_date is not None:
        query += " AND t.date >= %s"
        params.append(start_date)

    if end_date is not None:
        query += " AND t.date <= %s"
        params.append(end_date)

    result = _fetch_one(conn, query, tuple(params))

    result["net_balance"] = (
        result["total_income"] - result["total_expense"]
    )

    return result


def get_expense_by_category(
    conn,
    user_id,
    start_date=None,
    end_date=None
):
    """
    Thống kê chi tiêu theo danh mục.

    Điểm cải tiến:
    - Sử dụng LEFT JOIN để giữ lại tất cả danh mục.
    - Danh mục chưa phát sinh giao dịch vẫn được hiển thị.
    - Các danh mục chưa phát sinh chi tiêu có total_expense = 0.
    - Điều kiện ngày được đặt trong ON thay vì WHERE
      để không làm mất các danh mục chưa có giao dịch.
    """

    _validate_user(user_id)

    join_conditions = [
        "t.category_id = c.id",
        "t.user_id = c.user_id"
    ]

    params = []

    if start_date is not None:
        join_conditions.append("t.date >= %s")
        params.append(start_date)

    if end_date is not None:
        join_conditions.append("t.date <= %s")
        params.append(end_date)

    query = f"""
        SELECT
            c.id AS category_id,
            c.name AS category_name,

            COALESCE(
                SUM(t.amount),
                0
            ) AS total_expense,

            COUNT(t.id) AS transaction_count

        FROM categories c

        LEFT JOIN transactions t
            ON {" AND ".join(join_conditions)}

        WHERE c.user_id = %s
          AND c.type = 'expense'

        GROUP BY c.id, c.name

        ORDER BY total_expense DESC, c.name
    """

    params.append(user_id)

    return _fetch_all(conn, query, tuple(params))


def get_monthly_summary(conn, user_id, year=None):
    """Thống kê thu nhập và chi tiêu theo từng tháng."""

    _validate_user(user_id)

    query = """
        SELECT
            TO_CHAR(t.date, 'YYYY-MM') AS month,

            COALESCE(
                SUM(
                    CASE
                        WHEN c.type = 'income'
                        THEN t.amount
                        ELSE 0
                    END
                ), 0
            ) AS total_income,

            COALESCE(
                SUM(
                    CASE
                        WHEN c.type = 'expense'
                        THEN t.amount
                        ELSE 0
                    END
                ), 0
            ) AS total_expense

        FROM transactions t

        JOIN categories c
            ON c.id = t.category_id

        WHERE t.user_id = %s
    """

    params = [user_id]

    if year is not None:

        if isinstance(year, bool) or not isinstance(year, int):
            raise ValueError("Năm phải là số nguyên.")

        query += " AND EXTRACT(YEAR FROM t.date) = %s"
        params.append(year)

    query += """
        GROUP BY TO_CHAR(t.date, 'YYYY-MM')
        ORDER BY month
    """

    results = _fetch_all(conn, query, tuple(params))

    for item in results:

        item["net_balance"] = (
            item["total_income"] - item["total_expense"]
        )

    return results
