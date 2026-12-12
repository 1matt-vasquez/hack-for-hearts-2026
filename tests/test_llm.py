from types import SimpleNamespace

from app.core.llm import ask_claude, build_summary, get_api_key
from app.core.model import suggest_features, train_baselines


def test_summary_has_no_rows(trial_tables):
    tables = {k: trial_tables[k] for k in ("gas_tests", "communities")}
    summary = build_summary(tables, max_chars=6000)
    assert "gas_tests" in summary
    assert "11509 rows" in summary
    assert tables["gas_tests"]["test_id"].iloc[0] not in summary
    assert len(summary) <= 6000


def test_summary_includes_model_metrics(generic_table):
    run = train_baselines(generic_table, "outcome", suggest_features(generic_table, "outcome"))
    summary = build_summary({"generic": generic_table}, run)
    assert "outcome" in summary
    assert "ROC AUC" in summary


def test_summary_truncates(trial_tables):
    summary = build_summary({"gas_tests": trial_tables["gas_tests"]}, max_chars=300)
    assert len(summary) <= 300


def test_ask_without_key():
    assert ask_claude("What stands out?", "summary", api_key=None).startswith("No API key set.")


def test_get_api_key_env(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert get_api_key({}) is None
    monkeypatch.setenv("ANTHROPIC_API_KEY", "env-key")
    assert get_api_key({}) == "env-key"
    assert get_api_key({"ANTHROPIC_API_KEY": "secret-key"}) == "secret-key"


class FakeClient:
    def __init__(self, response):
        self._response = response
        self.sent = None
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.sent = kwargs
        return self._response


def test_ask_returns_text_and_sends_only_summary():
    response = SimpleNamespace(
        stop_reason="end_turn",
        content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text="Answer.")],
    )
    client = FakeClient(response)
    out = ask_claude("Q?", "THE SUMMARY", api_key="k", client=client)
    assert out == "Answer."
    user_text = client.sent["messages"][0]["content"]
    assert "THE SUMMARY" in user_text and "Q?" in user_text


def test_ask_handles_refusal():
    response = SimpleNamespace(stop_reason="refusal", content=[])
    out = ask_claude("Q?", "s", api_key="k", client=FakeClient(response))
    assert out.startswith("Claude declined")
