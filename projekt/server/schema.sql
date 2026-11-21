CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY,
    email VARCHAR NOT NULL UNIQUE,
    name VARCHAR NOT NULL,
    password_hash VARCHAR NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT current_timestamp
);
CREATE TABLE IF NOT EXISTS accounts (
    id UUID PRIMARY KEY,
    name VARCHAR NOT NULL,
    currency VARCHAR NOT NULL DEFAULT 'EUR' CHECK (currency = 'EUR'),
    opening_balance DECIMAL(14,2) NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT current_timestamp
);
CREATE TABLE IF NOT EXISTS account_members (
    account_id UUID NOT NULL REFERENCES accounts(id),
    user_id UUID NOT NULL REFERENCES users(id),
    role VARCHAR NOT NULL CHECK (role IN ('admin', 'member')),
    PRIMARY KEY (account_id, user_id)
);
CREATE TABLE IF NOT EXISTS categories (
    id UUID PRIMARY KEY,
    code VARCHAR NOT NULL UNIQUE,
    name VARCHAR NOT NULL,
    kind VARCHAR NOT NULL CHECK (kind IN ('income', 'expense', 'investment'))
);
CREATE TABLE IF NOT EXISTS transactions (
    id UUID PRIMARY KEY,
    account_id UUID NOT NULL REFERENCES accounts(id),
    category_id UUID NOT NULL REFERENCES categories(id),
    date DATE NOT NULL,
    amount DECIMAL(14,2) NOT NULL CHECK (amount <> 0),
    description VARCHAR NOT NULL DEFAULT '',
    external_id VARCHAR,
    created_by UUID NOT NULL REFERENCES users(id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT current_timestamp,
    UNIQUE (account_id, external_id)
);
CREATE TABLE IF NOT EXISTS auth_tokens (
    token_hash VARCHAR PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id),
    expires_at TIMESTAMPTZ NOT NULL
);
