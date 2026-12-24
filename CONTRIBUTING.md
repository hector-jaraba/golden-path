# Contributing

Keep runtime files inside [skills/golden-path](skills/golden-path). Keep examples, tests and packaging outside. Avoid adding a root SKILL.md, which can make installers copy the entire project. Maintain identical licenses and update the explicit archive list in [tools/package.py](tools/package.py) when adding files.

## Validate

Run these commands from the repository root with Python 3.9+ and Git. They require no third-party packages.

```sh
python3 -B -m unittest discover -s evals -v
python3 -B tools/package.py
```

The [CI workflow](.github/workflows/validate.yml) checks Python 3.9 and 3.14. Follow the [evaluation protocol](evals/protocol.md) when changing how the agent interprets evidence. Include a small synthetic example and expected behavior for regressions. Never commit private project material.

Regenerate the public examples when changing the contract.

```sh
python3 -B skills/golden-path/scripts/render_report.py < examples/audit.json > examples/audit.md
python3 -B skills/golden-path/scripts/render_report.py < examples/partial.json > examples/partial.md
python3 -B skills/golden-path/scripts/render_report.py < examples/implementation.json > examples/implementation.md
python3 -B skills/golden-path/scripts/export.py handoff --all < examples/audit.json > examples/guardrails.md
```

## Release checklist

1. Match the name and version across the skill, [plugin manifest](plugin.json) and first release heading. Check author, support links and license.
2. Run the tests and behavioral cases. Extract the source archive into a clean directory and repeat validation. Test a local Skills CLI install in a separate clean project.
3. Inspect the three archives under dist. The standalone ZIP contains the installable golden-path folder. The OpenAI ZIP includes the root manifest, icon and identical skill under skills. The source ZIP contains the complete distributable project.
4. For an authorized release, publish the reviewed repository and verify the public installation command and support URLs. Check the [Skills directory](https://www.skills.sh/docs) separately.
5. For the plugin, follow the [OpenAI submission guide](https://developers.openai.com/plugins/deploy/submission). Upload the OpenAI archive with the verified publisher, resolve scans and submit for review. Approval and publication are external steps.
