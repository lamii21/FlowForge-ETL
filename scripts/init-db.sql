-- FlowForge ETL System - Database Initialization Script

-- Create database if it doesn't exist
SELECT 'CREATE DATABASE flowforge_etl'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'flowforge_etl')\gexec

-- Connect to the database
\c flowforge_etl;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- Create indexes for better performance
-- These will be created by Alembic migrations, but we can prepare the database

-- Set timezone
SET timezone = 'UTC';

-- Create a function to update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Grant necessary permissions
GRANT ALL PRIVILEGES ON DATABASE flowforge_etl TO flowforge;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO flowforge;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO flowforge;

-- Set default privileges for future tables
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON TABLES TO flowforge;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT ALL ON SEQUENCES TO flowforge;
