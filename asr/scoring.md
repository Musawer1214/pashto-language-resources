# Compare Pashto ASR transcripts

Use one UTF-8 JSON object per line, with a stable utterance ID, original reference and model prediction. Preserve empty predictions. Leave private transcripts out of Git.

```json
{"id":"example-1","reference":"سلام، نړۍ","prediction":"سلام نړۍ"}
```

Save the example as `pairs.jsonl` and run from the repository root.

```shell
python scripts/score_asr.py pairs.jsonl
```

This punctuation example gives raw WER 0.5 and normalized WER 0. It is a scorer check, not a model result.

## Evaluation protocol

1. Pin a revision of [FLEURS](https://huggingface.co/datasets/google/fleurs), select `ps_af` and reserve the test split for final reporting. Record the dataset revision and ID list. Verify that each model produced exactly one row per expected ID.
2. Record model revision, decoding settings, hardware, runtime, audio preprocessing and any known training overlap. Compare identical audio and references across systems.
3. Run the scorer separately for each model. It sums utterance edit distances and divides by total reference units. Scores are fractions and can exceed one. Words split on whitespace. Characters are Unicode code points including spaces.
4. Report both raw and normalized results. Normalization applies NFC, removes tatweel, replaces punctuation with spaces and collapses whitespace. It preserves diacritics and distinct Pashto letters. Inspect errors with a native speaker before generalizing across dialects.
5. Copy the metrics into a [benchmark record](../benchmarks/results/README.md) and attach a [run card](../experiments/README.md) with the inference and scoring commands. Request independent reproduction before claiming a reproduced result.
