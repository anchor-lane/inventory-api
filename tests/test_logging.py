import json
import logging

from app.log import JsonFormatter, trace_id, trace_id_of


def test_json_lines_carry_level_msg_time_and_trace_id() -> None:
    record = logging.makeLogRecord(
        {"name": "app", "levelno": 30, "levelname": "WARNING", "msg": "hi %s", "args": ("there",)}
    )
    record.status = 503  # passed as extra=
    token = trace_id.set("0af7651916cd43dd8448eb211c80319c")
    try:
        line = json.loads(JsonFormatter().format(record))
    finally:
        trace_id.reset(token)

    assert line["level"] == "warn"
    assert line["msg"] == "hi there"
    assert line["time"].endswith("Z")
    assert line["trace_id"] == "0af7651916cd43dd8448eb211c80319c"
    assert line["status"] == 503


def test_trace_id_comes_from_traceparent() -> None:
    header = "00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01"
    assert trace_id_of(header) == "0af7651916cd43dd8448eb211c80319c"
    assert trace_id_of("garbage") is None
    assert trace_id_of(None) is None
