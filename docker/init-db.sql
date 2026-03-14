-- Initialize database with pgvector extension
-- This script runs when PostgreSQL container starts for the first time

-- Create pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Create custom types
CREATE TYPE model_type_enum AS ENUM ('chat', 'embedding', 'completion');
CREATE TYPE job_status_enum AS ENUM ('pending', 'processing', 'completed', 'failed');

-- Grant permissions
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO torna;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO torna;
