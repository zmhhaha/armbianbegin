"""Verify model-read tolerance and control I/O bounds on actual HTTPX requests."""
import asyncio
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import httpx

sys.path.insert(0, str(Path(__file__).parents[1]))
from config import Alias
import upstream


class UpstreamTimeoutTests(unittest.TestCase):
    def test_buffered_and_streamed_calls_share_bounded_phase_timeouts(self):
        for seconds, expected in (
            (3600, {'connect': 10.0, 'read': 3600, 'write': 60.0, 'pool': 30.0}),
            (600, {'connect': 10.0, 'read': 600, 'write': 60.0, 'pool': 30.0}),
            (120, {'connect': 10.0, 'read': 120, 'write': 60.0, 'pool': 30.0}),
            (2.5, {'connect': 2.5, 'read': 2.5, 'write': 2.5, 'pool': 2.5}),
        ):
            for streaming in (False, True):
                with self.subTest(seconds=seconds, streaming=streaming):
                    alias = Alias(name='test', provider='test', base_url='https://provider.invalid/v1',
                                  model='test-model', api_key_env='TEST_MODEL_KEY',
                                  timeout_seconds=seconds, max_retries=0)
                    seen = []

                    def handle(request):
                        seen.append(request.extensions['timeout'])
                        if streaming:
                            return httpx.Response(200, content=b'data: [DONE]\n\n',
                                                  headers={'content-type': 'text/event-stream'})
                        return httpx.Response(200, json={'choices': []})

                    original = httpx.AsyncClient
                    transport = httpx.MockTransport(handle)

                    async def exercise():
                        if streaming:
                            response = await upstream.open_stream({'test': alias}, 'test', [], {})
                            try:
                                self.assertEqual(b''.join([chunk async for chunk in response.aiter()]),
                                                 b'data: [DONE]\n\n')
                            finally:
                                await response.aclose()
                        else:
                            response = await upstream.forward({'test': alias}, 'test', [], {})
                            self.assertEqual(response.status_code, 200)

                    with patch.dict(os.environ, {'TEST_MODEL_KEY': 'fake-key'}), patch.object(
                        upstream.httpx, 'AsyncClient',
                        lambda **kwargs: original(transport=transport, **kwargs),
                    ):
                        asyncio.run(exercise())
                    self.assertEqual(seen, [expected])


class VirtualClock:
    """Advance real asyncio timers without replacing timeout/cancellation code."""

    def __init__(self, loop):
        self.real_time = loop.time
        self.elapsed = 0.0

    def __call__(self):
        return self.real_time() + self.elapsed

    def advance(self, seconds):
        self.elapsed += seconds


class GatedNativeStream(httpx.AsyncByteStream):
    """A real native SSE prelude whose first content/failure can be held back."""

    def __init__(self, *, fail=False):
        self.fail = fail
        self.waiting = asyncio.Event()
        self.release = asyncio.Event()
        self.closed_event = asyncio.Event()
        self.closed = False
        self.cancelled = False

    async def __aiter__(self):
        yield self.event({'type': 'response.created', 'response': {'output': []}})
        self.waiting.set()
        try:
            await self.release.wait()
        except asyncio.CancelledError:
            self.cancelled = True
            raise
        if self.fail:
            yield self.event({'type': 'response.failed', 'response': {
                'status': 'failed', 'output': [],
                'error': {'code': 'server_error', 'type': 'server_error'},
            }})
        else:
            yield self.event({'type': 'response.output_text.delta', 'delta': 'synthetic content'})

    @staticmethod
    def event(value):
        return ('event: ' + value['type'] + '\ndata: ' + json.dumps(value) + '\n\n').encode()

    async def aclose(self):
        self.closed = True
        self.closed_event.set()


class NativeOpeningDeadlineTests(unittest.TestCase):
    @contextmanager
    def transport(self, streams):
        original = httpx.AsyncClient
        clients, responses, seen = [], [], []

        def handle(request):
            seen.append(request)
            response = httpx.Response(200, stream=streams[len(seen) - 1],
                                      headers={'content-type': 'text/event-stream'})
            responses.append(response)
            return response

        def client(**kwargs):
            value = original(transport=httpx.MockTransport(handle), **kwargs)
            clients.append(value)
            return value

        with patch.dict(os.environ, {'TEST_MODEL_KEY': 'fake-key'}), patch.object(
                upstream.httpx, 'AsyncClient', client):
            yield clients, responses, seen

    @staticmethod
    def open(*, max_retries=0, timeout_seconds=3600):
        alias = Alias(name='test', provider='test', base_url='https://provider.invalid/v1',
                      model='test-model', api_key_env='TEST_MODEL_KEY', timeout_seconds=timeout_seconds,
                      max_retries=max_retries, wire_api='responses')
        return upstream.open_stream({'test': alias}, 'test', [], {}, output_api='responses')

    @staticmethod
    async def settle():
        # Allow the real loop to run due TimerHandles and deliver cancellation.
        for _ in range(6):
            await asyncio.sleep(0)

    def assert_closed(self, clients, responses, streams):
        self.assertTrue(all(client.is_closed for client in clients))
        self.assertTrue(all(response.is_closed for response in responses))
        self.assertTrue(all(stream.closed for stream in streams))

    def test_native_metadata_can_wait_past_ten_minutes_before_content(self):
        async def exercise():
            loop = asyncio.get_running_loop()
            clock, source = VirtualClock(loop), GatedNativeStream()
            with patch.object(loop, 'time', clock), self.transport([source]) as (clients, responses, seen):
                opening = asyncio.create_task(self.open())
                await asyncio.wait_for(source.waiting.wait(), 1)
                clock.advance(1200)
                await self.settle()
                self.assertFalse(opening.done(), 'metadata-only waits must not retain the old 600s limit')
                self.assertFalse(source.cancelled)
                source.release.set()
                stream = await asyncio.wait_for(opening, 1)
                self.assertEqual(stream.status_code, 200)
                self.assertEqual(len(seen), 1)
                self.assertFalse(clients[0].is_closed, 'the returned stream owns its live connection')
                await stream.aclose()
                self.assert_closed(clients, responses, [source])

        asyncio.run(exercise())

    def test_same_metadata_wait_triggers_old_ten_minute_deadline(self):
        async def exercise():
            loop = asyncio.get_running_loop()
            clock, source = VirtualClock(loop), GatedNativeStream()
            with patch.object(loop, 'time', clock), self.transport([source]) as (clients, responses, seen):
                opening = asyncio.create_task(self.open(timeout_seconds=600))
                await asyncio.wait_for(source.waiting.wait(), 1)
                clock.advance(1200)
                await self.settle()
                self.assertTrue(opening.done(), 'the clock must actually dispatch expired timeout callbacks')
                with self.assertRaises(upstream.UpstreamError) as caught:
                    await opening
                self.assertEqual(caught.exception.status, 504)
                self.assertTrue(source.cancelled)
                self.assertEqual(len(seen), 1)
                self.assert_closed(clients, responses, [source])

        asyncio.run(exercise())

    def test_native_metadata_deadline_still_cancels_and_closes_at_one_hour(self):
        async def exercise():
            loop = asyncio.get_running_loop()
            clock, source = VirtualClock(loop), GatedNativeStream()
            with patch.object(loop, 'time', clock), self.transport([source]) as (clients, responses, seen):
                opening = asyncio.create_task(self.open())
                await asyncio.wait_for(source.waiting.wait(), 1)
                clock.advance(3601)
                with self.assertRaises(upstream.UpstreamError) as caught:
                    await asyncio.wait_for(opening, 1)
                self.assertEqual(caught.exception.status, 504)
                self.assertEqual(caught.exception.message, 'upstream stream deadline exceeded')
                self.assertEqual(len(seen), 1)
                self.assertTrue(source.cancelled)
                self.assert_closed(clients, responses, [source])

        asyncio.run(exercise())

    def test_caller_cancellation_closes_metadata_only_connection(self):
        async def exercise():
            source = GatedNativeStream()
            with self.transport([source]) as (clients, responses, seen):
                opening = asyncio.create_task(self.open(max_retries=2))
                await asyncio.wait_for(source.waiting.wait(), 1)
                opening.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await opening
                self.assertEqual(len(seen), 1, 'caller cancellation must not start another model request')
                self.assertTrue(source.cancelled)
                self.assert_closed(clients, responses, [source])

        asyncio.run(exercise())

    def test_native_retry_uses_remaining_original_deadline(self):
        async def exercise():
            loop = asyncio.get_running_loop()
            clock = VirtualClock(loop)
            first, second = GatedNativeStream(fail=True), GatedNativeStream()
            with patch.object(loop, 'time', clock), self.transport([first, second]) as (clients, responses, seen):
                opening = asyncio.create_task(self.open(max_retries=1))
                await asyncio.wait_for(first.waiting.wait(), 1)
                clock.advance(2400)
                first.release.set()
                await asyncio.wait_for(first.closed_event.wait(), 1)
                await self.settle()
                clock.advance(1)  # Run the actual asyncio retry-backoff timer.
                await self.settle()
                await asyncio.wait_for(second.waiting.wait(), 1)
                self.assertEqual(len(seen), 2)
                self.assertTrue(clients[0].is_closed)
                self.assertTrue(responses[0].is_closed)
                clock.advance(1100)
                await self.settle()
                self.assertFalse(opening.done(), 'the shared deadline should still have time left')
                clock.advance(100)
                with self.assertRaises(upstream.UpstreamError) as caught:
                    await asyncio.wait_for(opening, 1)
                self.assertEqual(caught.exception.status, 504)
                self.assertEqual(caught.exception.message, 'upstream stream deadline exceeded')
                self.assertTrue(second.cancelled)
                self.assertEqual(len(seen), 2, 'a retry must not reset the one-hour deadline')
                self.assert_closed(clients, responses, [first, second])

        asyncio.run(exercise())


if __name__ == '__main__':
    unittest.main()
