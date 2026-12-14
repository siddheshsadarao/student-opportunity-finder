import unittest
from datetime import date, timedelta
from ingestion.adapters.hackalendar import _convert, fetch
from ingestion.common import PoliteSession


class HackalendarTests(unittest.TestCase):
    def test_only_safe_transient_requests_are_retried(self):
        policy = PoliteSession().session.get_adapter('https://').max_retries
        self.assertEqual(policy.total,1)
        self.assertNotIn(403,policy.status_forcelist)
        self.assertEqual(policy.allowed_methods,frozenset({'GET'}))
    def event(self, **changes):
        row = dict(id='event-1', name='Real hackathon', status='published',
                   description='A real organiser event with published rules and registration details.',
                   registrationUrl='https://example.org/apply', organizer='Student Society',
                   startAt=(date.today()+timedelta(days=4)).isoformat(),
                   endAt=(date.today()+timedelta(days=5)).isoformat(), mode='online')
        return {**row, **changes}

    def test_event_dates_not_used_as_application_deadlines(self):
        item = _convert(self.event())
        self.assertIsNone(item.deadline)
        self.assertIsNone(item.deadline_at)
        self.assertEqual(item.mode,'Remote')
        self.assertEqual(item.application_url,'https://example.org/apply')

    def test_cancelled_closed_and_unsafe_links_not_imported(self):
        self.assertIsNone(_convert(self.event(status='cancelled')))
        self.assertIsNone(_convert(self.event(registrationDeadline='2000-01-01')))
        self.assertIsNone(_convert(self.event(startAt='2000-01-01',endAt='2000-01-02')))
        self.assertIsNone(_convert(self.event(registrationUrl='javascript:alert(1)')))

    def test_bad_response_fails_instead_of_recording_successful_empty_feed(self):
        class Session:
            def get_json(self,*args,**kwargs): return {'unexpected': []}
        with self.assertRaises(ValueError): fetch(Session())

    def test_only_complete_snapshots_allow_removed_events_to_be_hidden(self):
        class Session:
            completed_boards = []
            def get_json(self,*args,**kwargs): return {'data': [],'meta': {'hasMore': False}}
        session = Session()
        self.assertEqual(fetch(session),[])
        self.assertEqual(session.completed_boards,['public-events'])

        class PartialSession:
            completed_boards = []
            def get_json(self,*args,**kwargs): return {'data': [],'meta': {'hasMore': True,'nextOffset':100}}
        session = PartialSession()
        fetch(session,max_pages=1)
        self.assertEqual(session.completed_boards,[])
