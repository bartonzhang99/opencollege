-- Schema that the API created before Alembic owned it (main at 56c61a1). Do not update.
CREATE TABLE public.anonymous_counselor_usage (
    id character varying(160) NOT NULL,
    queries_used integer NOT NULL,
    updated_at timestamp with time zone NOT NULL
);
CREATE TABLE public.application_plan_tasks (
    id character varying(36) NOT NULL,
    plan_id character varying(36) NOT NULL,
    school_id character varying(64),
    template_key character varying(80),
    title_en character varying(240) NOT NULL,
    title_zh character varying(240) NOT NULL,
    description_en text NOT NULL,
    description_zh text NOT NULL,
    status character varying(24) NOT NULL,
    due_date date,
    notes text NOT NULL,
    citation_json text,
    sort_order integer NOT NULL,
    is_custom boolean NOT NULL,
    estimated_hours double precision,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);
CREATE TABLE public.application_plans (
    id character varying(36) NOT NULL,
    profile_id character varying(36) NOT NULL,
    user_id character varying(36),
    pathway character varying(32) NOT NULL,
    entry_term character varying(32) NOT NULL,
    major_slug character varying(64) NOT NULL,
    target_school_ids_json text NOT NULL,
    cc_id character varying(64),
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);
CREATE TABLE public.canonical_admissions_cycles (
    id character varying(36) NOT NULL,
    release_id character varying(36) NOT NULL,
    institution_slug character varying(64) NOT NULL,
    cycle character varying(16) NOT NULL,
    payload_json text NOT NULL
);
CREATE TABLE public.canonical_deadlines (
    id character varying(36) NOT NULL,
    release_id character varying(36) NOT NULL,
    institution_slug character varying(64) NOT NULL,
    cycle character varying(16) NOT NULL,
    plan character varying(32) NOT NULL,
    deadline_date character varying(16) NOT NULL,
    source_url character varying(1024) NOT NULL,
    payload_json text NOT NULL
);
CREATE TABLE public.canonical_essay_prompts (
    id character varying(36) NOT NULL,
    release_id character varying(36) NOT NULL,
    institution_slug character varying(64) NOT NULL,
    cycle character varying(16) NOT NULL,
    payload_json text NOT NULL
);
CREATE TABLE public.canonical_institutions (
    id character varying(36) NOT NULL,
    release_id character varying(36) NOT NULL,
    slug character varying(64) NOT NULL,
    ipeds_unitid integer,
    payload_json text NOT NULL
);
CREATE TABLE public.canonical_transfer_agreements (
    id character varying(36) NOT NULL,
    release_id character varying(36) NOT NULL,
    institution_slug character varying(64) NOT NULL,
    payload_json text NOT NULL
);
CREATE TABLE public.data_releases (
    release_id character varying(36) NOT NULL,
    version_tag character varying(64) NOT NULL,
    status character varying(32) NOT NULL,
    institution_count integer NOT NULL,
    claim_count integer NOT NULL,
    quarantined_count integer NOT NULL,
    quality_report_json text NOT NULL,
    content_hash character varying(64),
    published_at timestamp with time zone
);
CREATE TABLE public.institution_claims (
    id character varying(36) NOT NULL,
    snapshot_id character varying(36) NOT NULL,
    institution_slug character varying(64) NOT NULL,
    ipeds_unitid integer,
    cycle_year character varying(32),
    domain character varying(64) NOT NULL,
    field_key character varying(128) NOT NULL,
    value_json text NOT NULL,
    source_tier character varying(32) NOT NULL,
    source_url character varying(1024) NOT NULL,
    confidence double precision NOT NULL,
    observed_at timestamp with time zone NOT NULL,
    verified_by character varying(128),
    verified_at character varying(32),
    quarantined boolean NOT NULL,
    quarantine_reason text
);
CREATE TABLE public.institutions (
    id character varying(64) NOT NULL,
    slug character varying(64) NOT NULL,
    kind character varying(32) NOT NULL,
    payload text NOT NULL
);
CREATE TABLE public.kb_sources (
    id character varying(64) NOT NULL,
    name character varying(256) NOT NULL,
    url character varying(512) NOT NULL,
    cycle_year character varying(32) NOT NULL,
    last_fetched_at character varying(64),
    content_hash character varying(128),
    diff_status character varying(32) NOT NULL,
    confidence double precision,
    publish_state character varying(32) NOT NULL,
    payload text NOT NULL
);
CREATE TABLE public.majors (
    id character varying(64) NOT NULL,
    payload text NOT NULL
);
CREATE TABLE public.pathways (
    id character varying(128) NOT NULL,
    college_id character varying(64) NOT NULL,
    university_id character varying(64) NOT NULL,
    major_id character varying(64) NOT NULL,
    tag_eligible boolean NOT NULL,
    payload text NOT NULL
);
CREATE TABLE public.pipeline_runs (
    id character varying(64) NOT NULL,
    started_at character varying(64) NOT NULL,
    finished_at character varying(64),
    summary text NOT NULL
);
CREATE TABLE public.portfolio_activity_days (
    id character varying(36) NOT NULL,
    profile_id character varying(36) NOT NULL,
    activity_date date NOT NULL
);
CREATE TABLE public.portfolio_schools (
    id character varying(36) NOT NULL,
    portfolio_id character varying(36) NOT NULL,
    school_id character varying(64) NOT NULL,
    tier character varying(16) NOT NULL,
    sort_order integer NOT NULL
);
CREATE TABLE public.portfolio_steps (
    id character varying(36) NOT NULL,
    portfolio_id character varying(36) NOT NULL,
    school_id character varying(64),
    template_key character varying(80),
    stage character varying(24) NOT NULL,
    scope character varying(24) NOT NULL,
    title_en character varying(240) NOT NULL,
    title_zh character varying(240) NOT NULL,
    tip_en text NOT NULL,
    tip_zh text NOT NULL,
    status character varying(24) NOT NULL,
    due_date date,
    minutes integer NOT NULL,
    sort_order integer NOT NULL,
    is_custom boolean NOT NULL,
    source_label character varying(180),
    source_url text,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);
CREATE TABLE public.refresh_tokens (
    id character varying(36) NOT NULL,
    user_id character varying(36) NOT NULL,
    token_hash character varying(64) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    revoked_at timestamp with time zone,
    created_at timestamp with time zone NOT NULL
);
CREATE TABLE public.school_portfolios (
    id character varying(36) NOT NULL,
    profile_id character varying(36) NOT NULL,
    user_id character varying(36),
    name_en character varying(120) NOT NULL,
    name_zh character varying(120) NOT NULL,
    pathway character varying(32) NOT NULL,
    entry_term character varying(32) NOT NULL,
    major_slug character varying(64) NOT NULL,
    cc_id character varying(64),
    sort_order integer NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);
CREATE TABLE public.source_snapshots (
    id character varying(36) NOT NULL,
    connector_id character varying(64) NOT NULL,
    external_id character varying(128) NOT NULL,
    source_url character varying(1024) NOT NULL,
    content_sha256 character varying(64) NOT NULL,
    http_status integer NOT NULL,
    parser_version character varying(32) NOT NULL,
    fetched_at timestamp with time zone NOT NULL,
    raw_payload text NOT NULL
);
CREATE TABLE public.student_profiles (
    id character varying(36) NOT NULL,
    user_id character varying(36),
    payload text NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);
CREATE TABLE public.transfer_plans (
    id character varying(36) NOT NULL,
    profile_id character varying(36) NOT NULL,
    user_id character varying(36),
    cc_id character varying(64) NOT NULL,
    major_slug character varying(64) NOT NULL,
    target_school_ids_json text NOT NULL,
    current_gpa double precision NOT NULL,
    completed_transferable_units double precision NOT NULL,
    english_completed_count integer NOT NULL,
    math_completed boolean NOT NULL,
    course_statuses_json text NOT NULL,
    cal_getc_statuses_json text NOT NULL,
    updated_at timestamp with time zone NOT NULL
);
CREATE TABLE public.users (
    id character varying(36) NOT NULL,
    email character varying(320) NOT NULL,
    password_hash character varying(255),
    google_sub character varying(255),
    display_name character varying(120),
    preferred_locale character varying(16) NOT NULL,
    plan_tier character varying(32) NOT NULL,
    counselor_queries_used integer NOT NULL,
    is_active boolean NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL
);
ALTER TABLE ONLY public.anonymous_counselor_usage
    ADD CONSTRAINT anonymous_counselor_usage_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.application_plan_tasks
    ADD CONSTRAINT application_plan_tasks_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.application_plans
    ADD CONSTRAINT application_plans_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.canonical_admissions_cycles
    ADD CONSTRAINT canonical_admissions_cycles_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.canonical_deadlines
    ADD CONSTRAINT canonical_deadlines_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.canonical_essay_prompts
    ADD CONSTRAINT canonical_essay_prompts_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.canonical_institutions
    ADD CONSTRAINT canonical_institutions_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.canonical_transfer_agreements
    ADD CONSTRAINT canonical_transfer_agreements_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.data_releases
    ADD CONSTRAINT data_releases_pkey PRIMARY KEY (release_id);
ALTER TABLE ONLY public.institution_claims
    ADD CONSTRAINT institution_claims_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.institutions
    ADD CONSTRAINT institutions_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.kb_sources
    ADD CONSTRAINT kb_sources_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.majors
    ADD CONSTRAINT majors_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.pathways
    ADD CONSTRAINT pathways_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.pipeline_runs
    ADD CONSTRAINT pipeline_runs_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.portfolio_activity_days
    ADD CONSTRAINT portfolio_activity_days_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.portfolio_schools
    ADD CONSTRAINT portfolio_schools_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.portfolio_steps
    ADD CONSTRAINT portfolio_steps_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.school_portfolios
    ADD CONSTRAINT school_portfolios_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.source_snapshots
    ADD CONSTRAINT source_snapshots_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.student_profiles
    ADD CONSTRAINT student_profiles_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.transfer_plans
    ADD CONSTRAINT transfer_plans_pkey PRIMARY KEY (id);
ALTER TABLE ONLY public.canonical_admissions_cycles
    ADD CONSTRAINT uq_canonical_admissions_cycle UNIQUE (release_id, institution_slug, cycle);
ALTER TABLE ONLY public.canonical_institutions
    ADD CONSTRAINT uq_canonical_institutions_release_slug UNIQUE (release_id, slug);
ALTER TABLE ONLY public.institution_claims
    ADD CONSTRAINT uq_institution_claims_snapshot_field UNIQUE (snapshot_id, institution_slug, domain, field_key);
ALTER TABLE ONLY public.portfolio_activity_days
    ADD CONSTRAINT uq_portfolio_activity_day UNIQUE (profile_id, activity_date);
ALTER TABLE ONLY public.portfolio_schools
    ADD CONSTRAINT uq_portfolio_school UNIQUE (portfolio_id, school_id);
ALTER TABLE ONLY public.source_snapshots
    ADD CONSTRAINT uq_source_snapshots_connector_external_hash UNIQUE (connector_id, external_id, content_sha256);
ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);
CREATE INDEX ix_application_plan_tasks_plan_id ON public.application_plan_tasks USING btree (plan_id);
CREATE INDEX ix_application_plan_tasks_school_id ON public.application_plan_tasks USING btree (school_id);
CREATE UNIQUE INDEX ix_application_plans_profile_id ON public.application_plans USING btree (profile_id);
CREATE INDEX ix_application_plans_user_id ON public.application_plans USING btree (user_id);
CREATE INDEX ix_canonical_admissions_cycles_institution_slug ON public.canonical_admissions_cycles USING btree (institution_slug);
CREATE INDEX ix_canonical_admissions_cycles_release_id ON public.canonical_admissions_cycles USING btree (release_id);
CREATE INDEX ix_canonical_deadlines_institution_slug ON public.canonical_deadlines USING btree (institution_slug);
CREATE INDEX ix_canonical_deadlines_release_id ON public.canonical_deadlines USING btree (release_id);
CREATE INDEX ix_canonical_essay_prompts_institution_slug ON public.canonical_essay_prompts USING btree (institution_slug);
CREATE INDEX ix_canonical_essay_prompts_release_id ON public.canonical_essay_prompts USING btree (release_id);
CREATE INDEX ix_canonical_institutions_release_id ON public.canonical_institutions USING btree (release_id);
CREATE INDEX ix_canonical_institutions_slug ON public.canonical_institutions USING btree (slug);
CREATE INDEX ix_canonical_transfer_agreements_institution_slug ON public.canonical_transfer_agreements USING btree (institution_slug);
CREATE INDEX ix_canonical_transfer_agreements_release_id ON public.canonical_transfer_agreements USING btree (release_id);
CREATE INDEX ix_data_releases_content_hash ON public.data_releases USING btree (content_hash);
CREATE INDEX ix_data_releases_status ON public.data_releases USING btree (status);
CREATE UNIQUE INDEX ix_data_releases_version_tag ON public.data_releases USING btree (version_tag);
CREATE INDEX ix_institution_claims_domain ON public.institution_claims USING btree (domain);
CREATE INDEX ix_institution_claims_field_key ON public.institution_claims USING btree (field_key);
CREATE INDEX ix_institution_claims_institution_slug ON public.institution_claims USING btree (institution_slug);
CREATE INDEX ix_institution_claims_ipeds_unitid ON public.institution_claims USING btree (ipeds_unitid);
CREATE INDEX ix_institution_claims_snapshot_id ON public.institution_claims USING btree (snapshot_id);
CREATE INDEX ix_institution_claims_source_tier ON public.institution_claims USING btree (source_tier);
CREATE INDEX ix_institutions_kind ON public.institutions USING btree (kind);
CREATE UNIQUE INDEX ix_institutions_slug ON public.institutions USING btree (slug);
CREATE INDEX ix_pathways_college_id ON public.pathways USING btree (college_id);
CREATE INDEX ix_pathways_major_id ON public.pathways USING btree (major_id);
CREATE INDEX ix_pathways_university_id ON public.pathways USING btree (university_id);
CREATE INDEX ix_portfolio_activity_days_profile_id ON public.portfolio_activity_days USING btree (profile_id);
CREATE INDEX ix_portfolio_schools_portfolio_id ON public.portfolio_schools USING btree (portfolio_id);
CREATE INDEX ix_portfolio_schools_school_id ON public.portfolio_schools USING btree (school_id);
CREATE INDEX ix_portfolio_steps_portfolio_id ON public.portfolio_steps USING btree (portfolio_id);
CREATE INDEX ix_portfolio_steps_school_id ON public.portfolio_steps USING btree (school_id);
CREATE UNIQUE INDEX ix_refresh_tokens_token_hash ON public.refresh_tokens USING btree (token_hash);
CREATE INDEX ix_refresh_tokens_user_id ON public.refresh_tokens USING btree (user_id);
CREATE INDEX ix_school_portfolios_profile_id ON public.school_portfolios USING btree (profile_id);
CREATE INDEX ix_school_portfolios_user_id ON public.school_portfolios USING btree (user_id);
CREATE INDEX ix_source_snapshots_connector_id ON public.source_snapshots USING btree (connector_id);
CREATE INDEX ix_source_snapshots_content_sha256 ON public.source_snapshots USING btree (content_sha256);
CREATE INDEX ix_source_snapshots_external_id ON public.source_snapshots USING btree (external_id);
CREATE INDEX ix_student_profiles_user_id ON public.student_profiles USING btree (user_id);
CREATE UNIQUE INDEX ix_transfer_plans_profile_id ON public.transfer_plans USING btree (profile_id);
CREATE INDEX ix_transfer_plans_user_id ON public.transfer_plans USING btree (user_id);
CREATE UNIQUE INDEX ix_users_email ON public.users USING btree (email);
CREATE UNIQUE INDEX ix_users_google_sub ON public.users USING btree (google_sub);
ALTER TABLE ONLY public.application_plan_tasks
    ADD CONSTRAINT application_plan_tasks_plan_id_fkey FOREIGN KEY (plan_id) REFERENCES public.application_plans(id) ON DELETE CASCADE;
ALTER TABLE ONLY public.canonical_admissions_cycles
    ADD CONSTRAINT canonical_admissions_cycles_release_id_fkey FOREIGN KEY (release_id) REFERENCES public.data_releases(release_id);
ALTER TABLE ONLY public.canonical_deadlines
    ADD CONSTRAINT canonical_deadlines_release_id_fkey FOREIGN KEY (release_id) REFERENCES public.data_releases(release_id);
ALTER TABLE ONLY public.canonical_essay_prompts
    ADD CONSTRAINT canonical_essay_prompts_release_id_fkey FOREIGN KEY (release_id) REFERENCES public.data_releases(release_id);
ALTER TABLE ONLY public.canonical_institutions
    ADD CONSTRAINT canonical_institutions_release_id_fkey FOREIGN KEY (release_id) REFERENCES public.data_releases(release_id);
ALTER TABLE ONLY public.canonical_transfer_agreements
    ADD CONSTRAINT canonical_transfer_agreements_release_id_fkey FOREIGN KEY (release_id) REFERENCES public.data_releases(release_id);
ALTER TABLE ONLY public.institution_claims
    ADD CONSTRAINT institution_claims_snapshot_id_fkey FOREIGN KEY (snapshot_id) REFERENCES public.source_snapshots(id);
ALTER TABLE ONLY public.portfolio_schools
    ADD CONSTRAINT portfolio_schools_portfolio_id_fkey FOREIGN KEY (portfolio_id) REFERENCES public.school_portfolios(id) ON DELETE CASCADE;
ALTER TABLE ONLY public.portfolio_steps
    ADD CONSTRAINT portfolio_steps_portfolio_id_fkey FOREIGN KEY (portfolio_id) REFERENCES public.school_portfolios(id) ON DELETE CASCADE;
ALTER TABLE ONLY public.refresh_tokens
    ADD CONSTRAINT refresh_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);
ALTER TABLE ONLY public.student_profiles
    ADD CONSTRAINT student_profiles_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(id);
