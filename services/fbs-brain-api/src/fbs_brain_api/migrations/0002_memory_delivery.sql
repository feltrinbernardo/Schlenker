-- Records the provider receipt for an explicitly delivered curated memory.

ALTER TABLE memory_outbox
    ADD COLUMN IF NOT EXISTS delivered_reference TEXT;
