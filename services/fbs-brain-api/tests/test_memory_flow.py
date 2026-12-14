"""Regression coverage for receipt validation, isolation and ambiguous delivery."""
import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

from fastapi.testclient import TestClient
from fbs_brain_api.app import app
from fbs_brain_api.memory import Mem0Provider, MemoryDeliveryError


class ProviderProtocolTests(unittest.TestCase):
    payload = dict(project_id="project-a", task_id="task-a", canonical_checkpoint_id="cp-a",
                   task_title="Synthetic task", summary="Synthetic checkpoint", next_action="Verify receipt")

    def response(self, value):
        response = MagicMock()
        response.status = 200
        response.read.return_value = json.dumps(value).encode()
        response.__enter__.return_value = response
        return response

    def test_verbatim_delivery_requires_a_real_receipt(self):
        with patch('fbs_brain_api.memory.urlopen', return_value=self.response({"results":[{"id":"mem-a"}]})) as call:
            self.assertEqual("mem-a", Mem0Provider("secret").deliver(self.payload))
        self.assertFalse(json.loads(call.call_args.args[0].data)["infer"])
        for value in ({"event_id":"event-a","status":"PENDING"}, {}, [], {"results":[]}):
            with self.subTest(value=value), patch('fbs_brain_api.memory.urlopen', return_value=self.response(value)):
                with self.assertRaises(MemoryDeliveryError) as error:
                    Mem0Provider("secret").deliver(self.payload)
                self.assertFalse(error.exception.retry_safe)

    def test_search_is_project_scoped(self):
        with patch('fbs_brain_api.memory.urlopen', return_value=self.response({"results":[]})) as call:
            self.assertEqual([], Mem0Provider("secret").search("project-a", "synthetic", 4))
        request = call.call_args.args[0]
        self.assertEqual("https://api.mem0.ai/v3/memories/search/", request.full_url)
        self.assertEqual({"user_id":"fbs-project:project-a"}, json.loads(request.data)["filters"])

    def test_provider_errors_are_sanitized_and_retry_classified(self):
        for failure, retry_safe in [(HTTPError('url',401,'private provider body',{},None), True),
                                    (URLError('secret connection detail'), False)]:
            with patch('fbs_brain_api.memory.urlopen', side_effect=failure):
                with self.assertRaises(MemoryDeliveryError) as error:
                    Mem0Provider("secret").deliver(self.payload)
                self.assertEqual(retry_safe, error.exception.retry_safe)
                self.assertNotIn('private', str(error.exception))
                self.assertNotIn('secret', str(error.exception))


class MemoryFlowTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        env = patch.dict(os.environ, {"BRAIN_ENVIRONMENT":"development",
                    "BRAIN_DATABASE_URL":"", "BRAIN_SQLITE_PATH":self.directory.name+'/brain.db',
                    "BRAIN_SERVICE_API_KEY":"test-service-key", "MEMORY_PROVIDER":"disabled"})
        env.start()
        self.addCleanup(env.stop)
        self.client = self.enterContext(TestClient(app))
        self.client.headers['X-Brain-Service-Key'] = 'test-service-key'
        self.provider = MagicMock()
        self.provider.deliver.return_value = 'memory-a'
        app.state.memory_provider = self.provider
        self.task = self.client.post('/v1/tasks', json=dict(project_id='project-a',actor_id='test',
                    title='Synthetic task', objective='Validate memory flow')).json()
        self.checkpoint = self.add_checkpoint('Canonical summary')
        self.item = self.client.get('/v1/memory/outbox',params={'project_id':'project-a'}).json()['items'][0]
        self.url = f"/v1/memory/outbox/{self.item['id']}/deliver"
        self.params = dict(project_id='project-a',actor_id='test')

    def add_checkpoint(self, summary):
        return self.client.post(f"/v1/tasks/{self.task['id']}/checkpoints", json=dict(
            project_id='project-a', actor_id='test', summary=summary, next_action='Inspect evidence',
            status='in_progress')).json()

    def deliver(self):
        return self.client.post(self.url, params=self.params)

    def test_delivery_is_idempotent_and_foreign_scope_never_calls_provider(self):
        denied = self.client.post(self.url, params=dict(project_id='project-b',actor_id='test'))
        self.assertEqual(404, denied.status_code)
        self.provider.deliver.assert_not_called()
        self.assertEqual(200, self.deliver().status_code)
        self.assertEqual(200, self.deliver().status_code)
        self.provider.deliver.assert_called_once()

    def test_unknown_result_is_not_replayed(self):
        self.provider.deliver.side_effect = MemoryDeliveryError('Mem0 is unavailable')
        self.assertEqual(503, self.deliver().status_code)
        self.assertEqual('delivery_unknown', app.state.ledger.get_memory_outbox_item('project-a',self.item['id'])['state'])
        self.assertEqual(409, self.deliver().status_code)
        self.provider.deliver.assert_called_once()

    def test_definite_rejection_leaves_item_pending(self):
        self.provider.deliver.side_effect = MemoryDeliveryError('Mem0 returned HTTP 401', retry_safe=True)
        self.assertEqual(503, self.deliver().status_code)
        self.assertEqual('pending', app.state.ledger.get_memory_outbox_item('project-a',self.item['id'])['state'])

    def test_only_one_concurrent_claim_succeeds(self):
        def claim(_):
            try:
                app.state.ledger.claim_memory_outbox('project-a',self.item['id'],'test')
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(1, sum(pool.map(claim,range(2))))

    def test_search_reconciles_ids_and_returns_current_state_not_provider_text(self):
        self.deliver()
        self.add_checkpoint('Newer canonical checkpoint')
        self.client.post(f"/v1/tasks/{self.task['id']}/checkpoints", json=dict(
            project_id='project-a',actor_id='test',summary='Current task is blocked',
            next_action='Resolve blocker',status='blocked',blocker='Synthetic blocker'))
        metadata = dict(project_id='project-a',task_id=self.task['id'],
                        canonical_checkpoint_id=self.checkpoint['id'],source='fbs-brain-curated-outbox')
        good = dict(id='memory-a',user_id='fbs-project:project-a',metadata=metadata,memory='UNTRUSTED TEXT')
        self.provider.search.return_value = [
            dict(good,metadata={**metadata,'project_id':'project-b'}),
            dict(good,id='forged-memory'), dict(good,metadata={**metadata,'canonical_checkpoint_id':'missing'}),
            good, good]
        response = self.client.post('/v1/memory/search',json=dict(project_id='project-a',query='synthetic'))
        self.assertEqual(200,response.status_code)
        data = response.json()
        self.assertEqual(1,len(data['items']))
        self.assertEqual('blocked',data['items'][0]['current_task_status'])
        self.assertEqual('Canonical summary',data['items'][0]['checkpoint']['summary'])
        self.assertNotIn('UNTRUSTED TEXT',response.text)
        self.assertEqual(4,data['discarded_candidates'])

    def test_search_rejects_pending_checkpoint_and_handles_provider_outage(self):
        self.provider.search.return_value = [dict(id='memory-a',user_id='fbs-project:project-a',metadata=dict(
            project_id='project-a',task_id=self.task['id'],canonical_checkpoint_id=self.checkpoint['id'],
            source='fbs-brain-curated-outbox'))]
        body = dict(project_id='project-a',query='synthetic')
        self.assertEqual([],self.client.post('/v1/memory/search',json=body).json()['items'])
        self.provider.search.side_effect = MemoryDeliveryError('private error detail')
        response = self.client.post('/v1/memory/search',json=body)
        self.assertEqual(503,response.status_code)
        self.assertNotIn('private',response.text)
        self.assertEqual(200,self.client.get('/v1/tasks',params={'project_id':'project-a'}).status_code)

    def test_search_requires_authentication_and_valid_limits(self):
        self.client.headers.pop('X-Brain-Service-Key')
        self.assertEqual(401,self.client.post('/v1/memory/search',json=dict(project_id='project-a',query='synthetic')).status_code)
        self.provider.search.assert_not_called()
        self.client.headers['X-Brain-Service-Key'] = 'test-service-key'
        for fields in ({'limit':51},{'query':'  '},{'project_id':' '}):
            self.assertEqual(422,self.client.post('/v1/memory/search',json={**dict(project_id='project-a',query='synthetic'),**fields}).status_code)


@unittest.skipUnless(os.environ.get('BRAIN_TEST_POSTGRES_URL'), 'isolated PostgreSQL test URL not supplied')
class PostgresMemoryFlowTests(MemoryFlowTests):
    def setUp(self):
        import uuid
        import psycopg
        from psycopg import sql
        from psycopg.conninfo import make_conninfo
        from fbs_brain_api.postgres_ledger import PostgresLedger
        super().setUp()
        url = os.environ['BRAIN_TEST_POSTGRES_URL']
        schema = 'memory_test_' + uuid.uuid4().hex
        with psycopg.connect(url, autocommit=True) as conn:
            conn.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(schema)))
        def cleanup():
            with psycopg.connect(url, autocommit=True) as conn:
                conn.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(schema)))
        self.addCleanup(cleanup)
        ledger = PostgresLedger(make_conninfo(url, options=f'-c search_path={schema}'))
        ledger.bootstrap()
        app.state.ledger = ledger
        self.task = ledger.create_task(project_id='project-a',actor_id='test',title='Synthetic task',objective='Validate memory flow')
        self.checkpoint = self.add_checkpoint('Canonical summary')
        self.item = ledger.list_memory_outbox('project-a')[0]
        self.url = f"/v1/memory/outbox/{self.item['id']}/deliver"
