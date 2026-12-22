-- FastAPI is the only reader. No anon or authenticated Data API grants.
grant select (id, name, role) on public.profiles to service_role;
grant select (id, crop_name, disease_name, predicted_class, confidence, confidence_level,
              uncertain, matches, created_at) on public.predictions to service_role;
grant select (prediction_id, feedback_type, suggested_correction, remarks, location, created_at)
    on public.feedback to service_role;
grant select (id, prediction_id, expert_id, review_status, expert_label, expert_remarks, reviewed_at)
    on public.expert_reviews to service_role;
grant insert (prediction_id, expert_id, review_status, expert_label, expert_remarks)
    on public.expert_reviews to service_role;

-- One row per scan. Appending a review preserves previous decisions.
create view public.staff_cases with (security_invoker = true) as
select p.id, p.crop_name, p.disease_name, p.predicted_class, p.confidence,
       p.confidence_level, p.uncertain, p.matches, p.created_at,
       f.feedback_type, f.suggested_correction, f.remarks, f.location,
       f.created_at as feedback_at,
       coalesce(r.history, '[]'::jsonb) as reviews
from public.predictions p
left join public.feedback f on f.prediction_id = p.id
left join lateral (
    select jsonb_agg(jsonb_build_object(
        'review_status', e.review_status, 'expert_label', e.expert_label,
        'expert_remarks', e.expert_remarks, 'reviewed_at', e.reviewed_at,
        'reviewer', coalesce(a.name, 'Staff')
    ) order by e.reviewed_at desc, e.id desc) as history
    from public.expert_reviews e
    left join public.profiles a on a.id = e.expert_id
    where e.prediction_id = p.id
) r on true;
revoke all on public.staff_cases from public, anon, authenticated;
grant select on public.staff_cases to service_role;
