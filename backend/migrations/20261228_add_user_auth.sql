-- Add authentication fields to existing users.
-- Nullable columns preserve existing anonymous users.

ALTER TABLE users
ADD COLUMN IF NOT EXISTS email VARCHAR(255);

ALTER TABLE users
ADD COLUMN IF NOT EXISTS hashed_password VARCHAR(255);

-- Ensure registered users have unique email addresses.
CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email
ON users (email);
