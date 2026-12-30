CREATE TABLE IF NOT EXISTS users (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    salt TEXT NOT NULL,
    full_name TEXT NOT NULL DEFAULT '',
    email TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS categories (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
    icon TEXT NOT NULL DEFAULT '',
    color TEXT NOT NULL DEFAULT '',
    UNIQUE(user_id, name),
    UNIQUE(id, user_id)
);

CREATE TABLE IF NOT EXISTS accounts (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    account_type TEXT NOT NULL CHECK(account_type IN ('cash', 'bank', 'ewallet', 'other')),
    initial_balance BIGINT NOT NULL DEFAULT 0 CHECK(initial_balance >= 0),
    currency TEXT NOT NULL DEFAULT 'VND' CHECK(currency = 'VND'),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, name),
    UNIQUE(id, user_id)
);

CREATE TABLE IF NOT EXISTS transactions (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    amount BIGINT NOT NULL CHECK(amount > 0),
    note TEXT NOT NULL DEFAULT '',
    date DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(category_id, user_id) REFERENCES categories(id, user_id),
    FOREIGN KEY(account_id, user_id) REFERENCES accounts(id, user_id)
);

CREATE TABLE IF NOT EXISTS budgets (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id BIGINT NOT NULL,
    month TEXT NOT NULL CHECK(month ~ '^\d{4}-(0[1-9]|1[0-2])$'),
    limit_amount BIGINT NOT NULL CHECK(limit_amount > 0),
    UNIQUE(user_id, category_id, month),
    FOREIGN KEY(category_id, user_id) REFERENCES categories(id, user_id)
);

CREATE TABLE IF NOT EXISTS savings_goals (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    target_amount BIGINT NOT NULL CHECK(target_amount > 0),
    saved_amount BIGINT NOT NULL DEFAULT 0 CHECK(saved_amount BETWEEN 0 AND target_amount),
    deadline DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS debts (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    person TEXT NOT NULL,
    direction TEXT NOT NULL CHECK(direction IN ('lend', 'borrow')),
    amount BIGINT NOT NULL CHECK(amount > 0),
    paid_amount BIGINT NOT NULL DEFAULT 0 CHECK(paid_amount BETWEEN 0 AND amount),
    due_date DATE NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS recurring_transactions (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,
    amount BIGINT NOT NULL CHECK(amount > 0),
    frequency TEXT NOT NULL CHECK(frequency IN ('daily', 'weekly', 'monthly', 'yearly')),
    start_date DATE NOT NULL,
    end_date DATE,
    run_count INTEGER NOT NULL DEFAULT 0,
    note TEXT NOT NULL DEFAULT '',
    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
    FOREIGN KEY(category_id, user_id) REFERENCES categories(id, user_id),
    FOREIGN KEY(account_id, user_id) REFERENCES accounts(id, user_id)
);

CREATE TABLE IF NOT EXISTS transfers (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    from_account_id BIGINT NOT NULL,
    to_account_id BIGINT NOT NULL,
    amount BIGINT NOT NULL CHECK(amount > 0),
    transfer_date DATE NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK(from_account_id != to_account_id),
    FOREIGN KEY(from_account_id, user_id) REFERENCES accounts(id, user_id),
    FOREIGN KEY(to_account_id, user_id) REFERENCES accounts(id, user_id)
);

CREATE TABLE IF NOT EXISTS transaction_attachments (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    transaction_id BIGINT NOT NULL REFERENCES transactions(id) ON DELETE CASCADE,
    file_path TEXT NOT NULL,
    file_name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions(user_id, date);

CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category_id);

CREATE INDEX IF NOT EXISTS idx_transactions_account ON transactions(account_id);

CREATE INDEX IF NOT EXISTS idx_transfers_user_date ON transfers(user_id, transfer_date);

CREATE OR REPLACE VIEW v_account_balance AS
SELECT a.id AS account_id, a.user_id, a.name, a.account_type, a.currency,
       (a.initial_balance + COALESCE(SUM(m.change), 0))::BIGINT AS balance
FROM accounts a
LEFT JOIN (
    SELECT t.account_id, CASE c.type WHEN 'income' THEN t.amount ELSE -t.amount END AS change
    FROM transactions t JOIN categories c ON c.id = t.category_id
    UNION ALL SELECT from_account_id, -amount FROM transfers
    UNION ALL SELECT to_account_id, amount FROM transfers
) m ON m.account_id = a.id
GROUP BY a.id;

CREATE OR REPLACE VIEW v_budget_status AS
SELECT b.user_id, c.name AS category, b.month, b.limit_amount,
       COALESCE(SUM(t.amount), 0)::BIGINT AS spent,
       CASE
           WHEN COALESCE(SUM(t.amount), 0) > b.limit_amount THEN 'over'
           WHEN COALESCE(SUM(t.amount), 0) * 100 >= b.limit_amount * 80 THEN 'warning'
           ELSE 'ok'
       END AS status
FROM budgets b
JOIN categories c ON c.id = b.category_id
LEFT JOIN transactions t ON t.category_id = b.category_id AND to_char(t.date, 'YYYY-MM') = b.month
GROUP BY b.id, c.name;

CREATE OR REPLACE FUNCTION check_balance() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    ids BIGINT[];
    old_row JSONB := '{}';
    new_row JSONB := '{}';
BEGIN
    IF TG_OP <> 'INSERT' THEN old_row := to_jsonb(OLD); END IF;
    IF TG_OP <> 'DELETE' THEN new_row := to_jsonb(NEW); END IF;
    IF TG_OP = 'DELETE' AND NOT EXISTS (SELECT 1 FROM users WHERE id = OLD.user_id) THEN
        RETURN NULL;
    END IF;
    ids := ARRAY[
        old_row->>'account_id', new_row->>'account_id',
        old_row->>'from_account_id', new_row->>'from_account_id',
        old_row->>'to_account_id', new_row->>'to_account_id'
    ]::BIGINT[];
    PERFORM 1 FROM accounts WHERE id = ANY(ids) ORDER BY id FOR NO KEY UPDATE;
    IF EXISTS (SELECT 1 FROM v_account_balance WHERE account_id = ANY(ids) AND balance < 0) THEN
        RAISE EXCEPTION 'Số dư không đủ';
    END IF;
    RETURN NULL;
END $$;

CREATE OR REPLACE TRIGGER trg_tx_balance
AFTER INSERT OR UPDATE OR DELETE ON transactions
FOR EACH ROW EXECUTE FUNCTION check_balance();

CREATE OR REPLACE TRIGGER trg_tf_balance
AFTER INSERT OR UPDATE OR DELETE ON transfers
FOR EACH ROW EXECUTE FUNCTION check_balance();

CREATE OR REPLACE FUNCTION lock_category_type() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Không được đổi loại danh mục';
END $$;

CREATE OR REPLACE TRIGGER trg_category_type
BEFORE UPDATE OF type ON categories
FOR EACH ROW WHEN (OLD.type IS DISTINCT FROM NEW.type)
EXECUTE FUNCTION lock_category_type();
