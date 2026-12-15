
import json
from pathlib import Path

def test_demo_policy_has_version_and_refund_rule():
    path = Path(__file__).parents[1] / "data" / "sample_policies.json"
    data = json.loads(path.read_text())
    assert data["policy_version"]
    assert "30 calendar days" in data["refund_policy"]["rule"]
    assert data["refund_policy"]["requires_human_approval"] is True
