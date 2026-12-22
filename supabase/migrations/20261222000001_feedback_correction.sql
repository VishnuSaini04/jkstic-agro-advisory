-- A farmer's suggestion never changes a model result or an expert review.
alter table public.feedback
    add column suggested_correction varchar(160),
    add constraint feedback_correction_for_incorrect
        check (suggested_correction is null or
               (feedback_type = 'incorrect' and length(btrim(suggested_correction)) > 0));

grant insert (suggested_correction) on public.feedback to service_role;
