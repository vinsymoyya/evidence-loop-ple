# Evidence Loop

Evidence Loop is a PLE harness for engineering tasks that end in files or application records. It starts with a short workspace inventory, prompts the model to keep a source-linked record of work, and gives a fresh reviewer time to check the deliverable before a bounded repair pass.

`serve.py` starts the organizer's WebSocket bridge. `harness.py` handles model calls, task tools and time budgets. `prompts.py` supplies working and review instructions. The upstream `taskbridge.py` retains its original Apache 2.0 notice and comes from the [PLE kit](https://github.com/google-research/ple/tree/5cf736f8b6e6f28eea71cae52de0c3bedaa88fa2).

The runtime uses the model endpoint injected by the evaluator. The tool loop calls the task shell, reads and writes project files, and discovers declared MCP tools. PDF viewing uses Poppler or PyMuPDF when available inside the task container. The reviewer sees the task and handoff, selected file excerpts, basic output checks, and material drawing evidence when available.

## Evaluation

The manifest declares GPT-OSS 120B. The organizer supplies the model endpoint and credentials for hidden evaluation. Development inference used the compatible GPT-OSS 120B endpoint from Groq. The artifact checker accepted one IFC from the data-center site model task. That file earned 0.000 in local grading. The package covers one of the 29 development tasks.

Use the [official kit](https://github.com/google-research/ple) from Linux with Docker and Harbor 0.20.0. Access to the 29 development tasks requires an authorized Hugging Face read credential. Keep credentials in the host environment or a local file outside this repository.

```sh
uv run python -m kit check ../ple-evidence-loop --cancel-test
uv run python eval/run.py ../ple-evidence-loop
uv run python -m kit artifacts ../ple-evidence-loop
```

Use separate evaluation copies for budget controls and model comparisons. Set `PLE_PROFILE` for each run.

| Profile | Solve turns | Review turns | Repair turns | Purpose |
| --- | ---: | ---: | ---: | --- |
| baseline | 52 | 0 | 0 | Basic tool loop |
| lean | 52 | 0 | 0 | Inventory, domain instructions and checkpoint |
| balanced | 52 | 4 | 8 | Candidate configuration |
| continuation | 64 | 0 | 0 | Same total turn cap as balanced |
| deep | 82 | 7 | 14 | Higher-cost sensitivity check |

Keep the judge, task revision and provider settings constant across comparable runs. Start a fresh task container for each trial. The kit generates and hashes the artifacts used for official scoring.
