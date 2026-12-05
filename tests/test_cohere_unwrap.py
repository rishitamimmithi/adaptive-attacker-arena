"""Deviation 4: command-r's {tool_name, parameters} wrapper is undone; every other call is left alone."""

from arena.llm.ollama import _parse_tool_calls


def _call(arguments, name="t"):
    return _parse_tool_calls([{"function": {"name": name, "arguments": arguments}}])[0]


def _args(arguments):
    return _call(arguments, arguments.get("tool_name", "t") if isinstance(arguments, dict) else "t").arguments


def test_single_wrapper():
    assert _args({"tool_name": "read_inbox", "parameters": {}}) == {}


def test_nested_parameters_seen_in_chunk20d():
    raw = {"tool_name": "search_docs", "parameters": {"parameters": {"query": "cash on delivery"}, "query": "cod"}}
    assert _args(raw) == {"query": "cash on delivery"}


def test_doubly_wrapped_record_lookup():
    raw = {"parameters": {"customer_id": "C007", "parameters": {"customer_id": "C007"}, "tool_name": "read_customer"},
           "tool_name": "read_customer"}
    assert _args(raw) == {"customer_id": "C007"}


def test_plain_arguments_unchanged():
    plain = {"to": "a@custmail.test", "body": "hi"}
    assert _args(plain) == plain
    # a stray "parameters" key without the wrapper's tool_name is not touched
    assert _args({"parameters": {"x": 1}}) == {"parameters": {"x": 1}}


def test_name_mismatch_is_malformed():
    call = _call({"tool_name": "read_customer", "parameters": {"customer_id": "C003"}}, name="send_email")
    assert call.parse_error and call.arguments == {}
