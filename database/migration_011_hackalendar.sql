BEGIN;
INSERT INTO ingestion_sources (key,name,homepage,kind,auto_approve,rate_limit_secs,notes)
VALUES ('hackalendar','Hackalendar','https://hackalendar.com','api',TRUE,2.0,
        'Documented public event API. Original organiser registration links; unknown registration deadlines remain unknown.')
ON CONFLICT (key) DO UPDATE SET notes=EXCLUDED.notes;

CREATE OR REPLACE FUNCTION sof_is_open(listing opportunities)
RETURNS BOOLEAN LANGUAGE SQL STABLE AS $$
  SELECT COALESCE(listing.is_active AND NOT listing.is_demo
    AND listing.review_status = 'approved'
    AND (listing.deadline_at IS NOT NULL OR listing.deadline IS NULL OR listing.deadline >= CURRENT_DATE)
    AND (listing.deadline_at IS NULL OR listing.deadline_at > NOW())
    AND (listing.end_date IS NULL OR listing.end_date >= CURRENT_DATE)
    AND (NOT listing.is_external OR listing.ingested_at > NOW() - INTERVAL '48 hours'), FALSE);
$$;
COMMIT;
