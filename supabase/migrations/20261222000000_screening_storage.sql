-- Run once on the intended Supabase project. A conflicting table name should
-- stop deployment so an existing schema is never silently repurposed.
create table public.profiles (
    id uuid primary key references auth.users (id) on delete cascade,
    name text,
    role text not null default 'user' check (role in ('user', 'expert', 'administrator')),
    created_at timestamptz not null default now()
);

create table public.predictions (
    id uuid primary key,
    user_id uuid references public.profiles (id) on delete set null,
    crop_name text,
    predicted_class text not null,
    disease_name text,
    confidence numeric not null check (confidence between 0 and 1),
    confidence_level text not null check (confidence_level in ('Low', 'Moderate', 'High')),
    is_healthy boolean,
    uncertain boolean not null,
    model_version text,
    matches jsonb not null check (jsonb_typeof(matches) = 'array'),
    created_at timestamptz not null default now(),
    check (not uncertain or (is_healthy is null and disease_name is null)),
    check (is_healthy is not true or disease_name is null)
);

create table public.feedback (
    id uuid primary key default gen_random_uuid(),
    prediction_id uuid not null unique references public.predictions (id) on delete cascade,
    feedback_type text not null check (feedback_type in ('correct', 'incorrect', 'unsure', 'other')),
    remarks varchar(500),
    location varchar(120),
    created_at timestamptz not null default now()
);

create table public.expert_reviews (
    id uuid primary key default gen_random_uuid(),
    prediction_id uuid not null references public.predictions (id) on delete cascade,
    expert_id uuid references public.profiles (id) on delete set null,
    expert_label text,
    review_status text not null check (review_status in ('confirmed', 'corrected', 'inconclusive')),
    expert_remarks text,
    reviewed_at timestamptz not null default now()
);

create index predictions_user_created_idx on public.predictions (user_id, created_at desc);
create index predictions_created_idx on public.predictions (created_at);
create index reviews_prediction_idx on public.expert_reviews (prediction_id);
create index reviews_expert_idx on public.expert_reviews (expert_id);

-- There are no client policies or public history endpoints in this step.
alter table public.profiles enable row level security;
alter table public.predictions enable row level security;
alter table public.feedback enable row level security;
alter table public.expert_reviews enable row level security;

revoke all on table public.profiles, public.predictions, public.feedback, public.expert_reviews
    from public, anon, authenticated, service_role;

-- Only FastAPI needs these insert columns. PostgreSQL sets timestamps and
-- creates feedback IDs. Identity and review fields remain unavailable.
grant usage on schema public to service_role;
grant insert (id, crop_name, predicted_class, disease_name, confidence,
              confidence_level, is_healthy, uncertain, model_version, matches)
    on table public.predictions to service_role;
grant insert (prediction_id, feedback_type, remarks, location)
    on table public.feedback to service_role;
