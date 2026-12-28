-- Schema that the API created before Alembic owned it (main at 56c61a1). Do not update.
CREATE TABLE institutions (
	id VARCHAR(64) NOT NULL, 
	slug VARCHAR(64) NOT NULL, 
	kind VARCHAR(32) NOT NULL, 
	payload TEXT NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE majors (
	id VARCHAR(64) NOT NULL, 
	payload TEXT NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE pathways (
	id VARCHAR(128) NOT NULL, 
	college_id VARCHAR(64) NOT NULL, 
	university_id VARCHAR(64) NOT NULL, 
	major_id VARCHAR(64) NOT NULL, 
	tag_eligible BOOLEAN NOT NULL, 
	payload TEXT NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE kb_sources (
	id VARCHAR(64) NOT NULL, 
	name VARCHAR(256) NOT NULL, 
	url VARCHAR(512) NOT NULL, 
	cycle_year VARCHAR(32) NOT NULL, 
	last_fetched_at VARCHAR(64), 
	content_hash VARCHAR(128), 
	diff_status VARCHAR(32) NOT NULL, 
	confidence FLOAT, 
	publish_state VARCHAR(32) NOT NULL, 
	payload TEXT NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE pipeline_runs (
	id VARCHAR(64) NOT NULL, 
	started_at VARCHAR(64) NOT NULL, 
	finished_at VARCHAR(64), 
	summary TEXT NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE anonymous_counselor_usage (
	id VARCHAR(160) NOT NULL, 
	queries_used INTEGER NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE application_plans (
	id VARCHAR(36) NOT NULL, 
	profile_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	pathway VARCHAR(32) NOT NULL, 
	entry_term VARCHAR(32) NOT NULL, 
	major_slug VARCHAR(64) NOT NULL, 
	target_school_ids_json TEXT NOT NULL, 
	cc_id VARCHAR(64), 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE users (
	id VARCHAR(36) NOT NULL, 
	email VARCHAR(320) NOT NULL, 
	password_hash VARCHAR(255), 
	google_sub VARCHAR(255), 
	display_name VARCHAR(120), 
	preferred_locale VARCHAR(16) NOT NULL, 
	plan_tier VARCHAR(32) NOT NULL, 
	counselor_queries_used INTEGER NOT NULL, 
	is_active BOOLEAN NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE source_snapshots (
	id VARCHAR(36) NOT NULL, 
	connector_id VARCHAR(64) NOT NULL, 
	external_id VARCHAR(128) NOT NULL, 
	source_url VARCHAR(1024) NOT NULL, 
	content_sha256 VARCHAR(64) NOT NULL, 
	http_status INTEGER NOT NULL, 
	parser_version VARCHAR(32) NOT NULL, 
	fetched_at DATETIME NOT NULL, 
	raw_payload TEXT NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_source_snapshots_connector_external_hash UNIQUE (connector_id, external_id, content_sha256)
);
CREATE TABLE data_releases (
	release_id VARCHAR(36) NOT NULL, 
	version_tag VARCHAR(64) NOT NULL, 
	status VARCHAR(32) NOT NULL, 
	institution_count INTEGER NOT NULL, 
	claim_count INTEGER NOT NULL, 
	quarantined_count INTEGER NOT NULL, 
	quality_report_json TEXT NOT NULL, 
	content_hash VARCHAR(64), 
	published_at DATETIME, 
	PRIMARY KEY (release_id)
);
CREATE TABLE school_portfolios (
	id VARCHAR(36) NOT NULL, 
	profile_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	name_en VARCHAR(120) NOT NULL, 
	name_zh VARCHAR(120) NOT NULL, 
	pathway VARCHAR(32) NOT NULL, 
	entry_term VARCHAR(32) NOT NULL, 
	major_slug VARCHAR(64) NOT NULL, 
	cc_id VARCHAR(64), 
	sort_order INTEGER NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE portfolio_activity_days (
	id VARCHAR(36) NOT NULL, 
	profile_id VARCHAR(36) NOT NULL, 
	activity_date DATE NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_portfolio_activity_day UNIQUE (profile_id, activity_date)
);
CREATE TABLE transfer_plans (
	id VARCHAR(36) NOT NULL, 
	profile_id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	cc_id VARCHAR(64) NOT NULL, 
	major_slug VARCHAR(64) NOT NULL, 
	target_school_ids_json TEXT NOT NULL, 
	current_gpa FLOAT NOT NULL, 
	completed_transferable_units FLOAT NOT NULL, 
	english_completed_count INTEGER NOT NULL, 
	math_completed BOOLEAN NOT NULL, 
	course_statuses_json TEXT NOT NULL, 
	cal_getc_statuses_json TEXT NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id)
);
CREATE TABLE student_profiles (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36), 
	payload TEXT NOT NULL, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE TABLE application_plan_tasks (
	id VARCHAR(36) NOT NULL, 
	plan_id VARCHAR(36) NOT NULL, 
	school_id VARCHAR(64), 
	template_key VARCHAR(80), 
	title_en VARCHAR(240) NOT NULL, 
	title_zh VARCHAR(240) NOT NULL, 
	description_en TEXT NOT NULL, 
	description_zh TEXT NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	due_date DATE, 
	notes TEXT NOT NULL, 
	citation_json TEXT, 
	sort_order INTEGER NOT NULL, 
	is_custom BOOLEAN NOT NULL, 
	estimated_hours FLOAT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(plan_id) REFERENCES application_plans (id) ON DELETE CASCADE
);
CREATE TABLE refresh_tokens (
	id VARCHAR(36) NOT NULL, 
	user_id VARCHAR(36) NOT NULL, 
	token_hash VARCHAR(64) NOT NULL, 
	expires_at DATETIME NOT NULL, 
	revoked_at DATETIME, 
	created_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(user_id) REFERENCES users (id)
);
CREATE TABLE institution_claims (
	id VARCHAR(36) NOT NULL, 
	snapshot_id VARCHAR(36) NOT NULL, 
	institution_slug VARCHAR(64) NOT NULL, 
	ipeds_unitid INTEGER, 
	cycle_year VARCHAR(32), 
	domain VARCHAR(64) NOT NULL, 
	field_key VARCHAR(128) NOT NULL, 
	value_json TEXT NOT NULL, 
	source_tier VARCHAR(32) NOT NULL, 
	source_url VARCHAR(1024) NOT NULL, 
	confidence FLOAT NOT NULL, 
	observed_at DATETIME NOT NULL, 
	verified_by VARCHAR(128), 
	verified_at VARCHAR(32), 
	quarantined BOOLEAN NOT NULL, 
	quarantine_reason TEXT, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_institution_claims_snapshot_field UNIQUE (snapshot_id, institution_slug, domain, field_key), 
	FOREIGN KEY(snapshot_id) REFERENCES source_snapshots (id)
);
CREATE TABLE canonical_institutions (
	id VARCHAR(36) NOT NULL, 
	release_id VARCHAR(36) NOT NULL, 
	slug VARCHAR(64) NOT NULL, 
	ipeds_unitid INTEGER, 
	payload_json TEXT NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_canonical_institutions_release_slug UNIQUE (release_id, slug), 
	FOREIGN KEY(release_id) REFERENCES data_releases (release_id)
);
CREATE TABLE canonical_admissions_cycles (
	id VARCHAR(36) NOT NULL, 
	release_id VARCHAR(36) NOT NULL, 
	institution_slug VARCHAR(64) NOT NULL, 
	cycle VARCHAR(16) NOT NULL, 
	payload_json TEXT NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_canonical_admissions_cycle UNIQUE (release_id, institution_slug, cycle), 
	FOREIGN KEY(release_id) REFERENCES data_releases (release_id)
);
CREATE TABLE canonical_deadlines (
	id VARCHAR(36) NOT NULL, 
	release_id VARCHAR(36) NOT NULL, 
	institution_slug VARCHAR(64) NOT NULL, 
	cycle VARCHAR(16) NOT NULL, 
	"plan" VARCHAR(32) NOT NULL, 
	deadline_date VARCHAR(16) NOT NULL, 
	source_url VARCHAR(1024) NOT NULL, 
	payload_json TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(release_id) REFERENCES data_releases (release_id)
);
CREATE TABLE canonical_transfer_agreements (
	id VARCHAR(36) NOT NULL, 
	release_id VARCHAR(36) NOT NULL, 
	institution_slug VARCHAR(64) NOT NULL, 
	payload_json TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(release_id) REFERENCES data_releases (release_id)
);
CREATE TABLE canonical_essay_prompts (
	id VARCHAR(36) NOT NULL, 
	release_id VARCHAR(36) NOT NULL, 
	institution_slug VARCHAR(64) NOT NULL, 
	cycle VARCHAR(16) NOT NULL, 
	payload_json TEXT NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(release_id) REFERENCES data_releases (release_id)
);
CREATE TABLE portfolio_schools (
	id VARCHAR(36) NOT NULL, 
	portfolio_id VARCHAR(36) NOT NULL, 
	school_id VARCHAR(64) NOT NULL, 
	tier VARCHAR(16) NOT NULL, 
	sort_order INTEGER NOT NULL, 
	PRIMARY KEY (id), 
	CONSTRAINT uq_portfolio_school UNIQUE (portfolio_id, school_id), 
	FOREIGN KEY(portfolio_id) REFERENCES school_portfolios (id) ON DELETE CASCADE
);
CREATE TABLE portfolio_steps (
	id VARCHAR(36) NOT NULL, 
	portfolio_id VARCHAR(36) NOT NULL, 
	school_id VARCHAR(64), 
	template_key VARCHAR(80), 
	stage VARCHAR(24) NOT NULL, 
	scope VARCHAR(24) NOT NULL, 
	title_en VARCHAR(240) NOT NULL, 
	title_zh VARCHAR(240) NOT NULL, 
	tip_en TEXT NOT NULL, 
	tip_zh TEXT NOT NULL, 
	status VARCHAR(24) NOT NULL, 
	due_date DATE, 
	minutes INTEGER NOT NULL, 
	sort_order INTEGER NOT NULL, 
	is_custom BOOLEAN NOT NULL, 
	source_label VARCHAR(180), 
	source_url TEXT, 
	created_at DATETIME NOT NULL, 
	updated_at DATETIME NOT NULL, 
	PRIMARY KEY (id), 
	FOREIGN KEY(portfolio_id) REFERENCES school_portfolios (id) ON DELETE CASCADE
);
CREATE INDEX ix_institutions_kind ON institutions (kind);
CREATE UNIQUE INDEX ix_institutions_slug ON institutions (slug);
CREATE INDEX ix_pathways_university_id ON pathways (university_id);
CREATE INDEX ix_pathways_college_id ON pathways (college_id);
CREATE INDEX ix_pathways_major_id ON pathways (major_id);
CREATE UNIQUE INDEX ix_application_plans_profile_id ON application_plans (profile_id);
CREATE INDEX ix_application_plans_user_id ON application_plans (user_id);
CREATE UNIQUE INDEX ix_users_email ON users (email);
CREATE UNIQUE INDEX ix_users_google_sub ON users (google_sub);
CREATE INDEX ix_source_snapshots_external_id ON source_snapshots (external_id);
CREATE INDEX ix_source_snapshots_connector_id ON source_snapshots (connector_id);
CREATE INDEX ix_source_snapshots_content_sha256 ON source_snapshots (content_sha256);
CREATE INDEX ix_data_releases_content_hash ON data_releases (content_hash);
CREATE UNIQUE INDEX ix_data_releases_version_tag ON data_releases (version_tag);
CREATE INDEX ix_data_releases_status ON data_releases (status);
CREATE INDEX ix_school_portfolios_profile_id ON school_portfolios (profile_id);
CREATE INDEX ix_school_portfolios_user_id ON school_portfolios (user_id);
CREATE INDEX ix_portfolio_activity_days_profile_id ON portfolio_activity_days (profile_id);
CREATE UNIQUE INDEX ix_transfer_plans_profile_id ON transfer_plans (profile_id);
CREATE INDEX ix_transfer_plans_user_id ON transfer_plans (user_id);
CREATE INDEX ix_student_profiles_user_id ON student_profiles (user_id);
CREATE INDEX ix_application_plan_tasks_school_id ON application_plan_tasks (school_id);
CREATE INDEX ix_application_plan_tasks_plan_id ON application_plan_tasks (plan_id);
CREATE UNIQUE INDEX ix_refresh_tokens_token_hash ON refresh_tokens (token_hash);
CREATE INDEX ix_refresh_tokens_user_id ON refresh_tokens (user_id);
CREATE INDEX ix_institution_claims_field_key ON institution_claims (field_key);
CREATE INDEX ix_institution_claims_snapshot_id ON institution_claims (snapshot_id);
CREATE INDEX ix_institution_claims_domain ON institution_claims (domain);
CREATE INDEX ix_institution_claims_institution_slug ON institution_claims (institution_slug);
CREATE INDEX ix_institution_claims_source_tier ON institution_claims (source_tier);
CREATE INDEX ix_institution_claims_ipeds_unitid ON institution_claims (ipeds_unitid);
CREATE INDEX ix_canonical_institutions_release_id ON canonical_institutions (release_id);
CREATE INDEX ix_canonical_institutions_slug ON canonical_institutions (slug);
CREATE INDEX ix_canonical_admissions_cycles_release_id ON canonical_admissions_cycles (release_id);
CREATE INDEX ix_canonical_admissions_cycles_institution_slug ON canonical_admissions_cycles (institution_slug);
CREATE INDEX ix_canonical_deadlines_release_id ON canonical_deadlines (release_id);
CREATE INDEX ix_canonical_deadlines_institution_slug ON canonical_deadlines (institution_slug);
CREATE INDEX ix_canonical_transfer_agreements_institution_slug ON canonical_transfer_agreements (institution_slug);
CREATE INDEX ix_canonical_transfer_agreements_release_id ON canonical_transfer_agreements (release_id);
CREATE INDEX ix_canonical_essay_prompts_institution_slug ON canonical_essay_prompts (institution_slug);
CREATE INDEX ix_canonical_essay_prompts_release_id ON canonical_essay_prompts (release_id);
CREATE INDEX ix_portfolio_schools_portfolio_id ON portfolio_schools (portfolio_id);
CREATE INDEX ix_portfolio_schools_school_id ON portfolio_schools (school_id);
CREATE INDEX ix_portfolio_steps_portfolio_id ON portfolio_steps (portfolio_id);
CREATE INDEX ix_portfolio_steps_school_id ON portfolio_steps (school_id);
