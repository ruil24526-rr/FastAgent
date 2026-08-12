"""Tests for the local trace recorder MVP and AgentTracer."""

from __future__ import annotations

import asyncio
import io
import json
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from fastagent import AgentTracer
from fastagent_trace import TraceEvent, TraceRecorder, TraceValidationError


class TraceEventTests(unittest.TestCase):
    def test_valid_event_creation(self) -> None:
        event = TraceEvent("trace-1", "step-1", "agent", "started", metadata={"attempt": 1})

        self.assertEqual(event.trace_id, "trace-1")
        self.assertEqual(event.metadata, {"attempt": 1})

    def test_empty_required_fields_are_rejected(self) -> None:
        for field_name in ("trace_id", "step_id", "event_type"):
            values = {"trace_id": "trace", "step_id": "step", "event_type": "agent"}
            values[field_name] = ""
            with self.subTest(field_name=field_name):
                with self.assertRaisesRegex(TraceValidationError, field_name):
                    TraceEvent(status="started", **values)

    def test_invalid_status_is_rejected(self) -> None:
        with self.assertRaisesRegex(TraceValidationError, "status must be one of"):
            TraceEvent("trace", "step", "agent", "pending")
        with self.assertRaisesRegex(TraceValidationError, "status must be one of"):
            TraceEvent("trace", "step", "agent", [])  # type: ignore[arg-type]

    def test_negative_duration_is_rejected(self) -> None:
        with self.assertRaisesRegex(TraceValidationError, "duration_ms"):
            TraceEvent("trace", "step", "agent", "success", duration_ms=-0.1)

    def test_non_json_metadata_is_rejected(self) -> None:
        with self.assertRaisesRegex(TraceValidationError, "JSON-compatible"):
            TraceEvent("trace", "step", "agent", "started", metadata={"bad": {1, 2}})

    def test_to_dict_is_json_serializable(self) -> None:
        event = TraceEvent("trace", "step", "tool_result", "success", metadata={"items": [1, 2]})

        self.assertEqual(json.loads(json.dumps(event.to_dict())), event.to_dict())


class TraceRecorderTests(unittest.TestCase):
    def test_recorder_preserves_order_and_trace_id(self) -> None:
        recorder = TraceRecorder(trace_id="trace-1")
        first = TraceEvent("trace-1", "start", "agent", "started")
        second = TraceEvent("trace-1", "end", "agent", "success")

        recorder.record(first)
        recorder.record(second)

        self.assertEqual([event.step_id for event in recorder.events], ["start", "end"])
        self.assertEqual({event.trace_id for event in recorder.events}, {"trace-1"})
        self.assertIsInstance(recorder.events, tuple)

    def test_recorder_rejects_another_trace_id_when_configured(self) -> None:
        recorder = TraceRecorder(trace_id="trace-1")

        with self.assertRaisesRegex(ValueError, "does not match"):
            recorder.record(TraceEvent("trace-2", "step", "agent", "started"))

    def test_write_jsonl_preserves_order(self) -> None:
        recorder = TraceRecorder()
        recorder.record(TraceEvent("trace", "first", "agent", "started"))
        recorder.record(TraceEvent("trace", "second", "agent", "success"))

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "trace.jsonl"
            recorder.write_jsonl(output_path)
            lines = output_path.read_text(encoding="utf-8").splitlines()

        self.assertEqual(len(lines), 2)
        self.assertEqual([json.loads(line)["step_id"] for line in lines], ["first", "second"])


class AgentTracerOutputTests(unittest.TestCase):
    def test_print_tree_renders_nested_spans_metadata_and_total_duration(self) -> None:
        tracer = AgentTracer(name="output")
        with patch(
            "fastagent.tracer.time.perf_counter",
            side_effect=[1.0, 1.1, 1.2, 1.5, 2.0, 2.25],
        ):
            with tracer.span("outer", metadata={"model": "test"}):
                with tracer.span("inner"):
                    pass
            with tracer.span("final"):
                pass

        output = io.StringIO()
        with redirect_stdout(output):
            tracer.print_tree()

        rendered = output.getvalue()
        self.assertIn("AgentTracer 追踪报告", rendered)
        self.assertIn("总耗时 1250ms", rendered)
        self.assertIn("├── \033[36mouter", rendered)
        self.assertIn("│   └── \033[36minner", rendered)
        self.assertIn("└── \033[36mfinal", rendered)
        self.assertIn("model=test", rendered)

    def test_print_tree_handles_empty_tracer(self) -> None:
        tracer = AgentTracer(name="empty")

        output = io.StringIO()
        with redirect_stdout(output):
            tracer.print_tree()

        rendered = output.getvalue()
        self.assertIn("AgentTracer 追踪报告", rendered)
        self.assertIn("总耗时 0ms", rendered)
        self.assertEqual(rendered.count("─" * 50), 2)
        self.assertNotIn("└──", rendered)


class AgentTracerStatsTests(unittest.TestCase):
    """Tests for AgentTracer.stats() summary method."""

    def test_stats_empty_tracer(self) -> None:
        tracer = AgentTracer(name="empty")
        result = tracer.stats()
        self.assertEqual(result["total_spans"], 0)
        self.assertEqual(result["total_duration_ms"], 0.0)
        self.assertEqual(result["avg_duration_ms"], 0.0)
        self.assertEqual(result["max_depth"], 0)

    def test_stats_single_span(self) -> None:
        import time

        tracer = AgentTracer(name="single")
        with tracer.span("step1"):
            time.sleep(0.01)
        result = tracer.stats()
        self.assertEqual(result["total_spans"], 1)
        self.assertGreater(result["total_duration_ms"], 0)
        self.assertEqual(result["avg_duration_ms"], result["total_duration_ms"])
        self.assertEqual(result["min_duration_span"]["name"], "step1")
        self.assertEqual(result["max_duration_span"]["name"], "step1")
        self.assertEqual(result["max_depth"], 1)

    def test_stats_multiple_nested_spans(self) -> None:
        import time

        tracer = AgentTracer(name="nested")
        with tracer.span("outer"):
            time.sleep(0.01)
            with tracer.span("inner"):
                time.sleep(0.01)
        result = tracer.stats()
        self.assertEqual(result["total_spans"], 2)
        self.assertEqual(result["max_depth"], 2)
        self.assertIsNotNone(result["max_duration_span"])
        self.assertIsNotNone(result["min_duration_span"])
        self.assertGreaterEqual(
            result["max_duration_span"]["duration_ms"],
            result["min_duration_span"]["duration_ms"],
        )

    def test_stats_identifies_slowest_span(self) -> None:
        tracer = AgentTracer(name="timing")
        with tracer.span("fast"):
            pass
        with tracer.span("slow"):
            # 用一个极短的 sleep 拉开差距
            import time
            time.sleep(0.05)
        result = tracer.stats()
        self.assertEqual(result["max_duration_span"]["name"], "slow")
        self.assertEqual(result["min_duration_span"]["name"], "fast")


class AgentTracerTraceDecoratorTests(unittest.TestCase):
    """Tests for the AgentTracer.trace() decorator on sync functions."""

    def test_trace_sync_function_records_duration_and_result(self) -> None:
        tracer = AgentTracer(name="sync")

        @tracer.trace()
        def step() -> str:
            time.sleep(0.01)
            return "ok"

        result = step()

        self.assertEqual(result, "ok")
        span = tracer.to_dict()["children"][0]
        self.assertEqual(span["name"], "step")
        self.assertGreater(span["duration_ms"], 0)

    def test_trace_custom_name_and_metadata(self) -> None:
        tracer = AgentTracer(name="custom")

        @tracer.trace(name="llm-call", metadata={"model": "gpt-4o"})
        def step() -> None:
            return None

        step()

        span = tracer.to_dict()["children"][0]
        self.assertEqual(span["name"], "llm-call")
        self.assertEqual(span["metadata"], {"model": "gpt-4o"})

    def test_trace_preserves_function_metadata(self) -> None:
        tracer = AgentTracer(name="wraps")

        @tracer.trace()
        def step() -> int:
            """Docstring of step."""
            return 1

        self.assertEqual(step.__name__, "step")
        self.assertEqual(step.__doc__, "Docstring of step.")

    def test_trace_propagates_sync_exceptions(self) -> None:
        tracer = AgentTracer(name="errors")

        @tracer.trace()
        def step() -> None:
            raise RuntimeError("boom")

        with self.assertRaisesRegex(RuntimeError, "boom"):
            step()
        # The span is still closed when the exception escapes.
        self.assertEqual(len(tracer.to_dict()["children"]), 1)


class AgentTracerAsyncTraceDecoratorTests(unittest.IsolatedAsyncioTestCase):
    """Tests for the AgentTracer.trace() decorator on async functions."""

    async def test_trace_async_function_records_duration_and_result(self) -> None:
        tracer = AgentTracer(name="async")

        @tracer.trace()
        async def step() -> str:
            await asyncio.sleep(0.01)
            return "done"

        result = await step()

        self.assertEqual(result, "done")
        span = tracer.to_dict()["children"][0]
        self.assertEqual(span["name"], "step")
        self.assertGreater(span["duration_ms"], 0)

    async def test_trace_async_function_propagates_exceptions(self) -> None:
        tracer = AgentTracer(name="async-errors")

        @tracer.trace()
        async def step() -> None:
            await asyncio.sleep(0.001)
            raise RuntimeError("boom")

        with self.assertRaisesRegex(RuntimeError, "boom"):
            await step()
        self.assertEqual(len(tracer.to_dict()["children"]), 1)


class AgentTracerPrintTreeTests(unittest.TestCase):
    def test_print_tree_includes_nested_spans_and_metadata(self) -> None:
        tracer = AgentTracer()
        with tracer.span("plan", metadata={"model": "demo"}):
            with tracer.span("tool"):
                pass
        with tracer.span("finish"):
            pass

        output = io.StringIO()
        with redirect_stdout(output):
            tracer.print_tree()

        report = output.getvalue()
        self.assertIn("├──", report)
        self.assertIn("plan", report)
        self.assertIn("model=demo", report)
        self.assertIn("└──", report)
        self.assertIn("tool", report)
        self.assertIn("finish", report)


class AgentTracerOutputTests(unittest.TestCase):
    def test_print_tree_renders_spans_and_total_duration(self) -> None:
        tracer = AgentTracer(name="demo-agent")
        with tracer.span("plan"):
            time.sleep(0.001)

        output = StringIO()
        with redirect_stdout(output):
            tracer.print_tree()

        rendered = output.getvalue()
        self.assertGreater(tracer.to_dict()["duration_ms"], 0)
        self.assertIn("总耗时", rendered)
        self.assertIn("plan", rendered)
