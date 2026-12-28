"""Generate data only. Evaluate cases against a clean API before mutation testing."""
import argparse
from collections import Counter
import json
from pathlib import Path
from urllib.request import Request, urlopen

from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field

from shop import BUGS, build

ROOT = Path(__file__).parent
CONTRACT = (ROOT / "contract.md").read_text()


class Case(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    name: str = Field(min_length=1, max_length=80)
    request: dict[str, str | int | bool | None]
    status: int
    expected: dict[str, int | str]


class Suite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cases: list[Case] = Field(min_length=1, max_length=30)


def generate(model, focus):
    instructions = ("Design at most 20 independent black-box API tests. Output only JSON "
                    "matching the schema. Calculate exact expected bodies. " + focus)
    body = {"model": model, "stream": False, "format": Suite.model_json_schema(),
            "messages": [{"role": "system", "content": instructions},
                         {"role": "user", "content": CONTRACT}],
            "options": {"temperature": 0, "seed": 91}}
    req = Request("http://127.0.0.1:11434/api/chat", data=json.dumps(body).encode(),
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=120) as response:
        text = json.load(response)["message"]["content"]
    return Suite.model_validate_json(text)


def signature(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def passes(client, case):
    response = client.post("/quote", json=case.request)
    return response.status_code == case.status and signature(response.json()) == signature(case.expected)


def evaluate(suite):
    valid, rejected, seen = [], [], set()
    names = Counter(c.name for c in suite.cases)
    with TestClient(build()) as client:
        for case in suite.cases:
            key = signature(case.request)
            if names[case.name] > 1:
                reason = "ambiguous name"
            elif key in seen:
                reason = "duplicate request"
            elif not passes(client, case):
                reason = "disagrees with reference"
            else:
                valid.append(case)
                seen.add(key)
                continue
            rejected.append({"case": case.name, "reason": reason})
    killed = {}
    for bug in BUGS:
        with TestClient(build(bug)) as client:
            hits = [case.name for case in valid if not passes(client, case)]
            if hits:
                killed[bug] = hits
    return dict(submitted=len(suite.cases), accepted=len(valid), rejected=rejected,
                killed=killed, survived=sorted(set(BUGS)-set(killed)),
                mutation_score=round(len(killed)/len(BUGS), 4))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", help="Installed Ollama model tag")
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    if args.model and args.replay:
        parser.error("Select one source")
    if args.replay:
        result = evaluate(Suite.model_validate_json(args.replay.read_bytes()))
    elif args.model:
        Path("out").mkdir(exist_ok=True)
        result = {"model": args.model}
        for name, focus in [("plain", "Include common orders."),
                            ("boundary", "Probe each limit and both neighbors. Combine rules.")]:
            suite = generate(args.model, focus)
            Path(f"out/{name}.json").write_text(suite.model_dump_json(indent=2))
            result[name] = evaluate(suite)
    else:
        examples = Suite.model_validate_json((ROOT / "examples.json").read_bytes())
        result = {"ordinary": evaluate(Suite(cases=examples.cases[:3])),
                  "extended": evaluate(examples)}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
