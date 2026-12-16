"""Each native receipt state claims only what its own evidence proves.

Synthetic receipts, thread stores and transcripts only. No native CLI, socket peer
or model is contacted; nothing here proves a live account or human reader.
"""
import json
import os
import socket
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from a2a.native_message import MessageError, NativeMessages

THREAD = '22222222-2222-4222-8222-222222222222'
OTHER_THREAD = '33333333-3333-4333-8333-333333333333'
RUN = 'a2a.native_message.subprocess.run'


class ReceiptSemanticsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.codex = self.root / 'codex'
        self.codex.mkdir()
        db = sqlite3.connect(self.codex / 'state_5.sqlite')
        db.execute('CREATE TABLE threads(id,cwd,source,archived)')
        db.execute("INSERT INTO threads VALUES(?,'/persona/fictional-b','vscode',0)", (THREAD,))
        db.commit(); db.close()
        db = sqlite3.connect(self.codex / 'thread_history_1.sqlite')
        db.execute('CREATE TABLE thread_items(thread_id,turn_id,item_type,item_json,rollout_ordinal)')
        db.commit(); db.close()
        self.config = {'receipts': str(self.root / 'receipts'), 'codex_home': str(self.codex),
                       'claude_home': str(self.root / 'claude'), 'codex': '/native/codex',
                       'senders': ['relay'], 'claude_wire_versions': ['2.1.280'],
                       'targets': {'agent_b': {'engine': 'codex', 'session': THREAD, 'cwd': '/persona/fictional-b'},
                                   'agent_c': {'engine': 'claude', 'cwd': '/persona/fictional-c'}}}
        self.platform = patch('a2a.native_message.sys.platform', 'darwin')
        self.platform.start()
        self.service = NativeMessages(self.config)

    def tearDown(self):
        self.platform.stop()
        self.tmp.cleanup()

    def queued(self):
        return SimpleNamespace(returncode=0, stdout=f'Queued message abc-123 for thread {THREAD}.', stderr='')

    def add(self, thread, turn, kind, value, order):
        db = sqlite3.connect(self.codex / 'thread_history_1.sqlite')
        db.execute('INSERT INTO thread_items VALUES(?,?,?,?,?)', (thread, turn, kind, json.dumps(value), order))
        db.commit(); db.close()

    def stored(self, request):
        return json.loads(self.service.path(request).read_text())

    def test_codex_queued_input_turn_and_reply_are_separate(self):
        with patch(RUN, return_value=self.queued()) as run:
            sent = self.service.send('req-1', 'agent_b', 'relay', 'Synthetic hello for a fictional peer.')
        self.assertEqual((sent['status'], sent['reply'], sent['received_message']), ('queued', None, None))
        marker = sent['marker']
        # The input turn exists, but no final answer yet: this is not a reply.
        self.add(THREAD, 'turn-1', 'userMessage', {'content': [{'text': marker + '\nbody'}]}, 1)
        self.add(THREAD, 'turn-1', 'agentMessage', {'phase': 'commentary', 'text': 'working'}, 2)
        seen = self.service.inspect('req-1')
        self.assertEqual((seen['status'], seen['reply']), ('queued', None))
        self.assertTrue(seen['received_message'].startswith(marker))
        # The receipt keeps only routing state: no input-turn flag and no message body.
        self.assertEqual(self.stored('req-1')['status'], 'queued')
        self.assertNotIn('received_message', self.stored('req-1'))
        self.assertNotIn('Synthetic hello', self.service.path('req-1').read_text())
        self.add(THREAD, 'turn-1', 'agentMessage', {'phase': 'final_answer', 'text': 'Synthetic reply.'}, 3)
        done = self.service.inspect('req-1')
        self.assertEqual((done['status'], done['reply'], done['evidence']),
                         ('replied', 'Synthetic reply.', 'native_thread_final'))
        self.assertEqual(run.call_count, 1)

    def test_codex_inspect_reads_only_the_configured_thread(self):
        with patch(RUN, return_value=self.queued()):
            marker = self.service.send('req-1', 'agent_b', 'relay', 'hello')['marker']
        self.add(OTHER_THREAD, 'elsewhere', 'userMessage', {'content': [{'text': marker + '\nbody'}]}, 1)
        self.add(OTHER_THREAD, 'elsewhere', 'agentMessage', {'phase': 'final_answer', 'text': 'Other thread.'}, 2)
        result = self.service.inspect('req-1')
        self.assertEqual((result['status'], result['reply'], result['received_message']), ('queued', None, None))

    def test_unconfirmed_queue_is_never_resent_and_only_native_evidence_upgrades_it(self):
        with patch(RUN, return_value=SimpleNamespace(returncode=1, stdout='', stderr='synthetic failure')) as run:
            self.assertEqual(self.service.send('req-2', 'agent_b', 'relay', 'hello')['status'], 'unconfirmed')
            self.assertEqual(self.service.send('req-2', 'agent_b', 'relay', 'hello')['status'], 'unconfirmed')
            self.assertEqual(run.call_count, 1)
        # A failed CLI response does not prove the queue rejected the input.
        marker = self.stored('req-2')['marker']
        self.add(THREAD, 'turn-2', 'userMessage', {'content': [{'text': marker + '\nbody'}]}, 1)
        self.add(THREAD, 'turn-2', 'agentMessage', {'phase': 'final_answer', 'text': 'Late reply.'}, 2)
        self.assertEqual(self.service.inspect('req-2')['status'], 'replied')

    def test_unknown_receipt_survives_restart_without_transport(self):
        with patch(RUN, side_effect=subprocess.TimeoutExpired('codex', 20)):
            self.assertEqual(self.service.send('req-3', 'agent_b', 'relay', 'hello')['status'], 'unknown')
        restarted = NativeMessages(self.config)
        with patch(RUN) as run:
            self.assertEqual(restarted.send('req-3', 'agent_b', 'relay', 'hello')['status'], 'unknown')
            self.assertEqual(restarted.inspect('req-3')['status'], 'unknown')
            run.assert_not_called()
        with self.assertRaises(MessageError):
            restarted.send('req-3', 'agent_b', 'relay', 'changed content')

    def test_refusal_before_transport_stays_prepared_and_retry_never_transmits(self):
        sockets = self.root / 'sockets'; sockets.mkdir(mode=0o700)
        peer = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        peer.bind(str(sockets / 'peer.sock')); peer.listen(1); peer.setblocking(False)
        registry = Path(self.config['claude_home']) / 'sessions'; registry.mkdir(parents=True)
        (registry / 'one.json').write_text(json.dumps({
            'sessionId': 'fictional-session', 'cwd': '/persona/fictional-c', 'kind': 'interactive',
            'pid': os.getpid(), 'messagingSocketPath': str(sockets / 'peer.sock'), 'version': '2.1.280'}))
        try:
            # No unique native transcript: refuse after claiming the ID, before any socket write.
            with self.assertRaisesRegex(MessageError, 'transcript'):
                self.service.send('req-4', 'agent_c', 'relay', 'hello')
            self.assertEqual(self.stored('req-4')['status'], 'prepared')
            for service in (self.service, NativeMessages(self.config)):
                self.assertEqual(service.send('req-4', 'agent_c', 'relay', 'hello')['status'], 'prepared')
            with self.assertRaises(BlockingIOError):
                peer.accept()
        finally:
            peer.close()

    def test_claude_submitted_delivered_and_replied_are_separate(self):
        transcript = self.root / 'claude.jsonl'
        earlier = [{'type': 'user', 'uuid': 'old', 'origin': {'kind': 'human'}, 'message': {'content': 'earlier private'}},
                   {'type': 'assistant', 'uuid': 'old-final', 'parentUuid': 'old',
                    'message': {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': 'earlier private reply'}]}}]
        transcript.write_text(''.join(json.dumps(r) + '\n' for r in earlier))
        record = {'request_id': 'req-5', 'sender': 'relay', 'recipient': 'agent_c', 'fingerprint': 'test',
                  'target': {'engine': 'claude'}, 'status': 'submitted', 'reply': None,
                  'transport_id': 'transport-5', 'transcript': str(transcript), 'offset': transcript.stat().st_size}
        self.service.save(record)
        self.assertEqual((self.service.inspect('req-5')['status'], self.stored('req-5')['reply']), ('submitted', None))

        def append(row):
            with transcript.open('a') as f:
                f.write(json.dumps(row) + '\n')
        append({'type': 'user', 'uuid': 'peer', 'origin': {'kind': 'peer', 'msg_id': 'transport-5'},
                'message': {'content': 'peer input'}})
        delivered = self.service.inspect('req-5')
        self.assertEqual((delivered['status'], delivered['reply']), ('delivered', None))
        append({'type': 'assistant', 'uuid': 'final', 'parentUuid': 'peer',
                'message': {'stop_reason': 'end_turn', 'content': [{'type': 'text', 'text': 'peer reply'}]}})
        replied = self.service.inspect('req-5')
        self.assertEqual((replied['status'], replied['reply'], replied['evidence']),
                         ('replied', 'peer reply', 'native_peer_turn_final'))
        self.assertNotIn('earlier private', self.service.path('req-5').read_text())


if __name__ == '__main__':
    unittest.main()
