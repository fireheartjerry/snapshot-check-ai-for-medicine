# Snapshot Check

Before a research editor reuses a field from a registry summary, Snapshot Check compares the claim against a pinned set of fictional sources. Each field gets a decision: match, abstain, or hold for review. It does not fetch live registry data or decide whether a medical claim is correct.

## Run

Use Python 3.12 or later. No third-party Python packages, configuration, credentials, or network services are required.

1. Run `python3 review_app_v2.py`.
2. Open `http://127.0.0.1:8766/`. Select “Current, matching sources” and click **Compare sources**.
3. Switch to “Old update, recent retrieval” and compare again. A recent retrieval does not make an old record fresh.
4. Switch to “Peer sources disagree.” Both source records appear and no preferred value is selected.
5. Return to the clean case and compare again. Stop the server with Ctrl+C.

## Method and evaluation

The app validates the pinned trial ID and snapshot version, normalizes typed fields, checks source-update age against a 24-hour example policy, and refuses to choose between disagreeing equally ranked sources. The metric is the number of fixture groups matching the expected verdict for **every** field. The revised implementation matched all five specified groups: current match, wrong version, missing field, stale source, and source disagreement. These scenarios are fictional and already known, not a fresh blind holdout. Run `python3 -m unittest -q` to reproduce the 21 local unit and HTTP tests in this source package. The video presents four actual local HTTP response captures; it is not a browser recording.

## Who benefits, and who could be harmed

Research editors could use this as a preview before updating summaries. A reader could be misled if a snapshot match were presented as current trial status, clinical advice, or independently established truth. The example shows provenance and makes uncertainty visible; an editor still needs to inspect real sources and confirm applicable policy. Do not submit personal or patient data to this prototype.

## Limitations, next steps, and attribution

The source snapshots and identities are fictional. The test set does not establish correctness against real registries or measure editorial usability. A further month would go toward independent blinded fixture design, evaluating policy against clearly attributed public data, and a usability study focused on how editors interpret abstentions. Python's standard library implements the runtime; there is no runtime AI model, external dataset, or API call. Codex assisted with implementation, test preparation, and documentation.

## Demo

[75-second demo video](snapshot-check-demo.mp4) showing the actual local request and response sequence.
