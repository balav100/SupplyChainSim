"""Run a real scenario and verify budget feasibility."""
import argparse
import json
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def verify(base):
    if urlparse(base).scheme != "https" and urlparse(base).hostname not in {"localhost", "127.0.0.1"}:
        raise ValueError("Public smoke tests require HTTPS.")
    with urlopen(base + "/", timeout=60) as page:
        assert b"<title>SupplyChainSim" in page.read()
    with urlopen(base + "/api/health", timeout=15) as health:
        assert json.load(health)["status"] == "ok"
    with urlopen(base + "/api/sample", timeout=15) as response:
        sample = json.load(response)["scenario"]
    request = Request(
        base + "/api/simulate", data=json.dumps(sample).encode(), headers={"Content-Type": "application/json"},
    )
    with urlopen(request, timeout=20) as response:
        result = json.load(response)
    assert len(result["trace"]) == 5
    assert len(result["alternatives"]) == 4
    assert max(row["max_cost"] for row in result["alternatives"]) <= sample["budget"]
    print(f"Feasible policies verified. Recommendation: {result['recommendation']}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    verify(parser.parse_args().url.rstrip("/"))
