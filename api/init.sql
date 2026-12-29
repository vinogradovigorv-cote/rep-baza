CREATE TABLE IF NOT EXISTS whitelist (
    phone TEXT PRIMARY KEY,
    added_at INTEGER
);
CREATE TABLE IF NOT EXISTS users (
    tg_id INTEGER PRIMARY KEY,
    phone TEXT,
    name TEXT,
    balance INTEGER DEFAULT 0,
    created_at INTEGER
);
CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_tg_id INTEGER,
    dt INTEGER,
    subject TEXT,
    status TEXT DEFAULT 'scheduled',
    created_at INTEGER
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER,
    amount INTEGER,
    lessons_count INTEGER,
    status TEXT,
    platega_order_id TEXT,
    created_at INTEGER
);
CREATE TABLE IF NOT EXISTS reminders_sent (
    lesson_id INTEGER,
    kind TEXT,
    PRIMARY KEY (lesson_id, kind)
);
