CREATE TABLE IF NOT EXISTS users (
    id BIGSERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    auth_provider VARCHAR(50) NOT NULL DEFAULT 'email',
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    last_active_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_profiles (
    user_id BIGINT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    age INT,
    gender VARCHAR(64),
    country_code VARCHAR(4),
    profession VARCHAR(128),
    goals_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    personality_traits_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    language VARCHAR(16) NOT NULL DEFAULT 'en',
    timezone VARCHAR(64) NOT NULL DEFAULT 'Europe/London',
    consent_flags_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    onboarding_complete BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS categories (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS scenario_bank (
    id BIGSERIAL PRIMARY KEY,
    category_id BIGINT NOT NULL REFERENCES categories(id),
    title VARCHAR(255) NOT NULL,
    scenario_text TEXT NOT NULL,
    difficulty INT NOT NULL DEFAULT 1,
    culture_tags_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    profession_tags_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    age_band_tags_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    format_type VARCHAR(32) NOT NULL DEFAULT 'mcq',
    source_type VARCHAR(32) NOT NULL DEFAULT 'human',
    quality_score NUMERIC(4,3) NOT NULL DEFAULT 0.8,
    active_flag BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS scenario_options (
    id BIGSERIAL PRIMARY KEY,
    scenario_id BIGINT NOT NULL REFERENCES scenario_bank(id) ON DELETE CASCADE,
    option_label VARCHAR(4) NOT NULL,
    option_text TEXT NOT NULL,
    rubric_vector_json JSONB NOT NULL DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS scenario_explanations (
    id BIGSERIAL PRIMARY KEY,
    scenario_id BIGINT NOT NULL REFERENCES scenario_bank(id) ON DELETE CASCADE,
    option_id BIGINT REFERENCES scenario_options(id),
    explanation_text TEXT NOT NULL,
    framework_refs_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    safety_review_status VARCHAR(32) NOT NULL DEFAULT 'approved'
);

CREATE TABLE IF NOT EXISTS daily_sessions (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    session_date DATE NOT NULL,
    assigned_scenarios_json JSONB NOT NULL DEFAULT '[]'::jsonb,
    completed_count INT NOT NULL DEFAULT 0,
    completion_status VARCHAR(32) NOT NULL DEFAULT 'in_progress',
    engagement_score NUMERIC(5,2) NOT NULL DEFAULT 0.0,
    UNIQUE(user_id, session_date)
);

CREATE TABLE IF NOT EXISTS user_responses (
    id BIGSERIAL PRIMARY KEY,
    session_id BIGINT NOT NULL REFERENCES daily_sessions(id) ON DELETE CASCADE,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    scenario_id BIGINT NOT NULL REFERENCES scenario_bank(id),
    selected_option_id BIGINT REFERENCES scenario_options(id),
    free_text_response TEXT,
    confidence INT NOT NULL DEFAULT 3,
    response_time_ms INT NOT NULL DEFAULT 0,
    submitted_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS response_evaluations (
    id BIGSERIAL PRIMARY KEY,
    response_id BIGINT UNIQUE NOT NULL REFERENCES user_responses(id) ON DELETE CASCADE,
    llm_eval_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    rule_eval_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    final_score_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    safety_flags_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    review_needed BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS trait_scores (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    trait_name VARCHAR(64) NOT NULL,
    score_value NUMERIC(5,2) NOT NULL DEFAULT 50.0,
    uncertainty NUMERIC(5,2) NOT NULL DEFAULT 20.0,
    updated_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE(user_id, trait_name)
);

CREATE TABLE IF NOT EXISTS trait_score_history (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    trait_name VARCHAR(64) NOT NULL,
    old_value NUMERIC(5,2) NOT NULL,
    new_value NUMERIC(5,2) NOT NULL,
    delta NUMERIC(6,2) NOT NULL,
    source_session_id BIGINT NOT NULL REFERENCES daily_sessions(id),
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS knowledge_chunks (
    id BIGSERIAL PRIMARY KEY,
    doc_id VARCHAR(128) NOT NULL,
    chunk_text TEXT NOT NULL,
    framework VARCHAR(128) NOT NULL,
    citation TEXT NOT NULL,
    version VARCHAR(32) NOT NULL DEFAULT 'v1',
    embedding VECTOR(1536)
);

CREATE TABLE IF NOT EXISTS moderation_events (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT,
    entity_type VARCHAR(32) NOT NULL,
    entity_id BIGINT,
    flag_type VARCHAR(64) NOT NULL,
    severity VARCHAR(16) NOT NULL,
    action_taken VARCHAR(64) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_scenario_category_diff ON scenario_bank(category_id, difficulty);
CREATE INDEX IF NOT EXISTS idx_user_responses_user_time ON user_responses(user_id, submitted_at);
CREATE INDEX IF NOT EXISTS idx_trait_scores_user ON trait_scores(user_id);
