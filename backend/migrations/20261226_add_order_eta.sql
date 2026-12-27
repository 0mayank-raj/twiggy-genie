-- Run once against the existing twiggy_genie database before restarting the API.
ALTER TABLE orders ADD COLUMN IF NOT EXISTS eta_minutes INTEGER NOT NULL DEFAULT 30;
ALTER TABLE orders ADD COLUMN IF NOT EXISTS distance_km DOUBLE PRECISION NOT NULL DEFAULT 0;
