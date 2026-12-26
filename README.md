# iFixAI Dashboard (Community)

Run inspections, review evidence and export JSON summaries in a local browser. This independent community project uses the [iFixAI Python API](https://github.com/ifixai-ai/iFixAi). The upstream team does not maintain it.

## Start the dashboard

Use Python 3.10 or newer. On macOS or Linux, run the following commands.

```sh
git clone https://github.com/Chameera-de/ifixai-dashboard-community.git
cd ifixai-dashboard-community
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
ifixai-dashboard
```

Open [127.0.0.1:8765](http://127.0.0.1:8765), select inspections and choose **Run audit**. Expand a result for evidence. **Export JSON** downloads a summary of the selected run. Stop the server with Ctrl+C.

The default demo uses the mock provider and reference fixture. Self-judging can introduce bias. Use the CLI with an independent judge for assurance.

## Optional HTTP agent

Set `IFIXAI_DASHBOARD_ENDPOINT` before starting the server. If required, supply `IFIXAI_DASHBOARD_KEY` in the server environment. Only use an endpoint you control or have permission to test. Live audits send prompts and judging requests to that endpoint and can incur charges.

The server binds to loopback and has no user accounts. Keep it on a trusted machine and avoid forwarding its port. The ten most recent summaries stay in memory until shutdown. Review evidence for sensitive data before sharing exports.

## Verify CLI agreement

```sh
python -m pip install '.[test]'
python -m pytest -q
```

The regression test compares the dashboard with this command in a temporary directory.

```sh
ifixai run --provider mock --fixture reference --eval-mode self \
  --test B09 --test B14 --test B25 --format json --output results
```

With iFixAI 4.4.0 the reference run yields B09 and B14 passing at 100% and B25 failing at 25%. The original dashboard used the SDK default limit of 200 grades, leaving some checks ungraded. This version uses the CLI's selection-based soft budget and single-judge configuration. The engine is pinned because the budget helpers come from its CLI module. Recheck parity before upgrading.

## License and origin

Apache-2.0. Adapted from [Chameera's dashboard branch](https://github.com/Chameera-de/iFixAi/tree/571540a20ec24d211364fa9e7a1e70482a2d1b74) with standalone packaging, community branding, evaluation configuration changes and regression tests.
