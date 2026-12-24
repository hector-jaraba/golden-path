<p align="center">
  <img src="assets/logo.png" width="116" height="116" alt="Three routes joining a golden arrow">
</p>

<h1 align="center">Golden Path</h1>

<p align="center"><strong>Reduce codebase entropy so humans and AI agents can make better decisions.</strong></p>

<p align="center">
  <a href="https://skills.sh/hector-jaraba/golden-path/golden-path">
    <img src="https://img.shields.io/badge/dynamic/xml?url=https://www.skills.sh/hector-jaraba/golden-path&amp;query=//span%5Bcontains(.,%27total+install%27)%5D/text()%5B1%5D&amp;label=skills.sh+installs&amp;labelColor=102f32&amp;color=ffcb52" alt="Golden Path installs on skills.sh">
  </a>
</p>

When a codebase solves the same problem several ways, which example should you follow? Golden Path is a skill that recommends **one clear approach for each recurring problem** and explains when an exception matters.

It finds competing patterns in code, tests, dependencies, folder layouts and architecture. It checks how widely each pattern is used, what changed recently in Git and what the project documentation recommends.

## Example · Three services, two ways to make HTTP requests

Two services make requests through a shared HTTP client. The third calls `fetch` directly. Golden Path checks the code and tests and finds that the shared client supports the same request and response behavior.

**Golden Path recommends using the shared client across all three services.** Only the third needs to change.

```diff
- return fetch(url)
+ return client.fetch(url)
```

Now anyone adding a request has one clear pattern to follow.

## Install

Run this command from your project and select your agent.

```sh
npx skills add hector-jaraba/golden-path
```

Add `-g` to make it available across projects.

## Use it

Send this prompt from your project.

```text
$golden-path
```

The audit is **read-only**. You get a prioritized report, examples to follow and a step-by-step adoption plan. If a change could alter behavior and the evidence is unclear, Golden Path leaves the decision open.

Golden Path starts with local evidence. It reads external documents only when you supply or authorize them. Adopting a standard updates project documentation and leaves agent instructions unchanged.

- **Large repository?** The report shows what’s left. Run `$golden-path` again in the same conversation to continue.
- **Planning a feature or starting a project?** Point Golden Path to a plan or spec to get guidance before writing code.

Created by Héctor Jaraba · [Contributing](CONTRIBUTING.md) · [Release notes](CHANGELOG.md) · [MIT License](LICENSE)
