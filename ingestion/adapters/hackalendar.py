"""Hackalendar's documented, key-free public event API."""
from datetime import date, datetime, timezone
from urllib.parse import urlparse

from ..common import (NormalisedOpportunity, clean_text, detect_skills,
                      parse_iso_date, parse_deadline_timestamp)

SOURCE_KEY = 'hackalendar'
API_URL = 'https://hackalendar.com/api/events'


def fetch(session, max_pages=3):
    results, seen, offset = [], set(), 0
    for _ in range(max_pages):
        payload = session.get_json(API_URL, params={'limit': 100, 'offset': offset})
        if not isinstance(payload, dict) or not isinstance(payload.get('data'), list):
            raise ValueError('Invalid Hackalendar response')
        for row in payload['data']:
            item = _convert(row)
            if item and item.source_id not in seen:
                results.append(item)
                seen.add(item.source_id)
        meta = payload.get('meta') or {}
        if not meta.get('hasMore'):
            session.completed_boards.append('public-events')
            break
        next_offset = meta.get('nextOffset')
        if not isinstance(next_offset, int) or next_offset <= offset:
            raise ValueError('Invalid Hackalendar pagination cursor')
        offset = next_offset
    return results


def _convert(row):
    if row.get('status') != 'published':
        return None
    title, source_id = clean_text(row.get('name')), str(row.get('id') or '')
    url = row.get('registrationUrl') or ''
    if not title or not source_id or urlparse(url).scheme not in ('https', 'http') or not urlparse(url).netloc:
        return None
    start, end = parse_iso_date(row.get('startAt')), parse_iso_date(row.get('endAt'))
    if (end or start) and (end or start) < date.today():
        return None
    end_at = parse_deadline_timestamp(row.get('endAt'))
    if end_at and end_at <= datetime.now(timezone.utc):
        return None
    # Event dates are not application deadlines. Preserve unknown cutoffs.
    deadline = parse_iso_date(row.get('registrationDeadline'))
    deadline_at = parse_deadline_timestamp(row.get('registrationDeadline'))
    if (deadline and deadline < date.today()) or (deadline_at and deadline_at <= datetime.now(timezone.utc)):
        return None
    description = clean_text(row.get('description'), limit=1800)
    location = clean_text(row.get('venue') or row.get('cityLabel')) or 'Location on organiser website'
    mode = {'online': 'Remote', 'hybrid': 'Hybrid', 'in_person': 'On-site'}.get(row.get('mode'), 'On-site')
    return NormalisedOpportunity(
        source=SOURCE_KEY, source_id=source_id, title=title,
        source_board='public-events',
        organization=clean_text(row.get('organizer')) or 'Hackalendar organiser',
        description=description, category_slug='hackathon', application_url=url,
        source_url=row.get('url') or API_URL, deadline=deadline, deadline_at=deadline_at,
        start_date=start, end_date=end, location=location, mode=mode,
        prize=clean_text(row.get('prizePool')) or None,
        eligibility='Check the organiser page for eligibility, registration status and location restrictions.',
        skills=detect_skills(title, description),
    )
