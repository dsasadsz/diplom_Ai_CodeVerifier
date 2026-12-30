import pytest

from backend.app.sandbox import lifecycle, recovery

CID = "a" * 64
RUN = "b" * 32
NAME = f"aicv-check-{RUN}"


@pytest.fixture
def engine(monkeypatch):
    calls = []
    replies = {"ps": f"{CID} {NAME} {RUN} exited", "rm": CID}

    def fake(*args):
        calls.append(args)
        reply = replies[args[0]]
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(recovery, "_docker", fake)
    return calls, replies


@pytest.mark.parametrize("state", ["created", "exited"])
def test_remove_only_requested_check(engine, state):
    calls, replies = engine
    replies["ps"] = f"{CID} {NAME} {RUN} {state}"
    assert recovery.recover(CID)
    lookup, removal = calls
    assert f"id={CID}" in lookup and "label=ai-codeverifier.check" in lookup
    assert removal == ("rm", CID)


def test_absent_check_does_nothing(engine):
    calls, replies = engine
    replies["ps"] = ""
    assert not recovery.recover(CID)
    assert len(calls) == 1


@pytest.mark.parametrize("value", ["", "latest", CID[:12], "--all", CID + "\n"])
def test_require_full_id(engine, value):
    with pytest.raises(ValueError):
        recovery.recover(value)
    assert not engine[0]


@pytest.mark.parametrize("row", [
    f"{CID} {NAME} {RUN} running",
    f"{CID} {NAME} {RUN} paused",
    f"{CID} {NAME} {RUN} restarting",
    f"{CID} other {RUN} exited",
    f"{CID} {NAME} {'d' * 32} exited",
    f"{'c' * 64} {NAME} {RUN} exited",
    f"{CID} aicv-check-short short exited",
    f"{CID} {NAME} {RUN} exited\n{CID} {NAME} {RUN} created",
    "unexpected",
])
def test_ambiguous_or_active_target_refused(engine, row):
    calls, replies = engine
    replies["ps"] = row
    with pytest.raises(lifecycle.SandboxError):
        recovery.recover(CID)
    assert len(calls) == 1


@pytest.mark.parametrize("result", ["", "c" * 64, lifecycle.SandboxError("rm failed")])
def test_no_false_success_on_cleanup_error(engine, result):
    calls, replies = engine
    replies["rm"] = result
    with pytest.raises(lifecycle.SandboxError):
        recovery.recover(CID)
    assert calls[-1] == ("rm", CID)
    assert len(calls) == 2


def test_diagnostic_uses_matching_name_and_label(monkeypatch):
    def fake(*args, **kwargs):
        if args[0] == "create":
            name = args[args.index("--name") + 1]
            label = args[args.index("--label") + 1]
            assert name.startswith("aicv-check-")
            assert label == "ai-codeverifier.check=" + name.removeprefix("aicv-check-")
        return "0" if args[0] == "wait" else CID

    monkeypatch.setattr(lifecycle, "_docker", fake)
    assert lifecycle.check("sha256:" + CID) == 0
