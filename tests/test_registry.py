import json

from src.eval.badcase_registry import BadcaseFlightLoop, BadcaseRegistry


def test_review_before_export(tmp_path):
    registry = BadcaseRegistry(storage_path=str(tmp_path / "registry.json"))
    path = tmp_path / "reviewed.json"
    flow = BadcaseFlightLoop(registry=registry, benchmark_path=str(path))
    example = dict(buggy_code="def f(): return 0", bug_description="Return one",
                   model_output="def f(): return 2", error_type="wrong_answer")
    case = registry.register(**example)
    assert registry.register(**example).id == case.id
    assert not path.exists()
    flow.on_review_confirmed(case.id, "Incorrect constant")
    rows = json.loads(path.read_text(encoding="utf-8"))
    assert [row["id"] for row in rows] == [case.id]
    assert rows[0]["root_cause"] == "Incorrect constant"
