# Can generated tests find a checkout bug?

Give a local language model a [checkout contract](contract.md). Ask for structured test cases, run each against a reference implementation and measure which deliberately broken implementations the surviving tests can detect. A test that expects incorrect arithmetic must never earn credit for finding a bug.

## Five-minute offline demo

Use Python 3.12 in a fresh virtual environment. FastAPI's test client runs the simulator in process.

~~~sh
python -m pip install -r requirements.txt
python -m unittest -v
python testgen.py
~~~

[Example results](results.json) are from **designed fixtures** in examples.json. The live model path is separate.

| Suite | Submitted | Valid distinct cases | Seeded defects caught |
|---|---:|---:|---:|
| Ordinary purchases | 3 | 3 | 1 of 9 |
| Extended with edge cases and two negative controls | 11 | 9 | 9 of 9 |

Try removing the case named "combined" and rerun. A member with a 5,000-cent basket and SAVE10 should pay 4,500 cents. That case simultaneously detects stacked discounts, free shipping applied one cent late and a shipping threshold calculated after discount. The duplicate and the incorrect expected total are deliberately rejected.

## Compare two prompts with a local model

With Ollama running and an instruction model installed, replace MODEL_TAG with the installed tag.

~~~sh
python testgen.py --model MODEL_TAG
python testgen.py --replay out/boundary.json
~~~

The first command requests ordinary examples, then requests tests near thresholds and combined rules. Both receive the same contract and JSON schema. The raw validated suites are saved to out/plain.json and out/boundary.json for replay. Only the simulator is called. Generated output is data, never executable Python. Paths and endpoints cannot be supplied by a test case.

## Reading the score

1. Reject malformed suites with Pydantic. A schema failure stops the run rather than silently dropping data.
2. Reject duplicate names, repeated accepted payloads and expected responses that disagree with the reference. Inspect disagreements manually because a reference implementation can also be wrong.
3. Run the remaining cases against each single-defect version. A defect is detected if at least one accepted case now fails. Divide distinct detected defects by nine.

The included provider test uses a mocked HTTP response. A real comparison should save the model tag, repeat across seeds, hold accepted suite size constant and use unseen defects. The two fixture suites differ in size and were written with knowledge of the simulator. They demonstrate the evaluation logic only.
