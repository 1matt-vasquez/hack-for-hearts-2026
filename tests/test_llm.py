from types import SimpleNamespace

from app.core.data import load_sample_tables
from app.core.llm import ask_claude, build_summary, get_api_key
from app.core.model import suggest_features, train_baselines


def test_summary_has_no_rows():
    tables = load_sample_tables()
    summary = build_summary(tables, max_chars=6000)
    strep = tables["strep_a_tests"]
    assert "strep_a_tests" in summary and "patient_register" in summary
    assert "2000 rows" in summary
    assert strep["test_id"].iloc[0] not in summary
    assert tables["patient_register"]["patient_id"].iloc[5] not in summary
    assert len(summary) <= 6000


def test_summary_includes_model_metrics():
    tables = load_sample_tables()
    df = tables["patient_register"]
    run = train_baselines(df, "high_risk", suggest_features(df, "high_risk"))
    summary = build_summary(tables, run)
    assert "high_risk" in summary
    assert "ROC AUC" in summary


def test_summary_truncates():
    summary = build_summary(load_sample_tables(), max_chars=300)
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
