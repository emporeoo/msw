CREATE TABLE accounts (
    id integer GENERATED ALWAYS AS IDENTITY (START WITH 2) PRIMARY KEY,
    guest_hash bytea NOT NULL UNIQUE CHECK (octet_length(guest_hash) = 32),
    created_at timestamptz NOT NULL DEFAULT now(),
    CHECK (id > 1)
);

CREATE TABLE players (
    id integer GENERATED ALWAYS AS IDENTITY (START WITH 2) PRIMARY KEY,
    account_id integer NOT NULL UNIQUE REFERENCES accounts(id),
    region integer NOT NULL CHECK (region = 4),
    profile jsonb NOT NULL CHECK (jsonb_typeof(profile) = 'object'),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CHECK (id > 1)
);
