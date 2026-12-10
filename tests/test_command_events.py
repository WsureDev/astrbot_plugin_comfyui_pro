import unittest
from unittest.mock import Mock

from test_workflow_catalog import Plugin


class Event:
    def __init__(self, message):
        self.message_str = message
        self.extra = {}
        self.stopped = False
        self.results = []

    def stop_event(self):
        self.stopped = True

    def plain_result(self, text):
        return text

    def set_extra(self, name, value):
        self.extra[name] = value

    def get_extra(self, name):
        return self.extra.get(name)

    def get_sender_id(self):
        return "test-user"


class CommandEventTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.plugin = Plugin.__new__(Plugin)

    async def test_qq_official_command_without_immediate_reply_consumes_event(self):
        submitted = []

        async def paint(event, direct_send):
            submitted.append(direct_send)
            if False:
                yield

        self.plugin._handle_paint_logic = paint
        for handler in ("cmd_paint", "cmd_paint_no", "cmd_reroll"):
            with self.subTest(handler=handler):
                event = Event("/画图 test")
                self.plugin._parse_draw_command_payload = lambda value: ("test", "", 1, None)
                replies = [reply async for reply in getattr(self.plugin, handler)(event)]
                self.assertEqual(replies, [])
                self.assertTrue(event.stopped)
        self.assertEqual(submitted, [False, True, True])

    async def test_command_results_are_available_before_event_stops(self):
        self.plugin._check_access = lambda event: (False, "access denied")
        self.plugin._remember_draw_failure = Mock()
        for handler in ("cmd_comfyui_help", "cmd_lora_test", "cmd_paint", "cmd_paint_no"):
            with self.subTest(handler=handler):
                event = Event("/画图 test")
                replies = []
                async for result in getattr(self.plugin, handler)(event):
                    self.assertFalse(event.stopped)
                    replies.append(result)
                self.assertEqual(replies, ["access denied"])
                self.assertTrue(event.stopped)

    async def test_reroll_usage_and_parse_error_consume_event(self):
        for payload in (("", "", 1, None), ValueError("bad options")):
            with self.subTest(payload=str(payload)):
                event = Event("/重绘")
                if isinstance(payload, ValueError):
                    self.plugin._parse_draw_command_payload = Mock(side_effect=payload)
                else:
                    self.plugin._parse_draw_command_payload = Mock(return_value=payload)
                replies = [result async for result in self.plugin.cmd_reroll(event)]
                self.assertTrue(replies)
                self.assertTrue(event.stopped)

    async def test_llm_tool_response_keeps_the_agent_turn_active(self):
        self.plugin._check_access = lambda event: (False, "access denied")
        self.plugin._remember_draw_failure = Mock()
        event = Event("conversation")
        result = [value async for value in self.plugin.comfyui_txt2img(event, prompt="test")]
        self.assertEqual(result, ["access denied"])
        self.assertFalse(event.stopped)
