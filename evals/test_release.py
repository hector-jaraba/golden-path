"""Check the published examples and distribution archives using the standard library."""

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.package import NAME, ROOT, RUNTIME, SKILL_DIR, package, version


def document_urls(markdown):
    links = re.findall(r"\]\(([^ )]+)\)", markdown)
    links.extend(re.findall(r'<(?:a|img)\b[^>]*?\b(?:href|src)="([^"]+)"', markdown))
    return links


class ReleaseTest(unittest.TestCase):
    def test_skill_identity_and_version(self):
        body = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        start, header, instructions = body.split("---", 2)
        self.assertEqual(start, "")
        self.assertIn(f"\nname: {NAME}\n", header)
        self.assertRegex(header, r"(?m)^description: [^<>\n]{1,1024}$")
        self.assertIn("license: MIT", header)
        self.assertTrue(instructions.strip())
        notes = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertEqual(notes.split("## ", 1)[1].splitlines()[0], version())
        self.assertIn("Copyright © 2026 Héctor Jaraba", (ROOT / "LICENSE").read_text(encoding="utf-8"))

    def test_cli_install_contains_only_runtime_files(self):
        # A root SKILL.md makes the Skills CLI install the entire repository.
        self.assertFalse((ROOT / "SKILL.md").exists())
        self.assertEqual(list((ROOT / "skills").rglob("SKILL.md")), [SKILL_DIR / "SKILL.md"])
        files = {path.relative_to(SKILL_DIR).as_posix() for path in SKILL_DIR.rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts}
        self.assertEqual(files, set(RUNTIME))
        self.assertEqual((SKILL_DIR / "LICENSE").read_bytes(), (ROOT / "LICENSE").read_bytes())

    def test_document_links_and_reference_reachability(self):
        guides = list((SKILL_DIR / "references").glob("*.md"))
        docs = [*ROOT.glob("*.md"), SKILL_DIR / "SKILL.md", *guides,
                *ROOT.glob("examples/*.md"), ROOT / "evals/protocol.md"]
        links = {}
        for doc in docs:
            links[doc] = set()
            for url in document_urls(doc.read_text(encoding="utf-8")):
                if url.startswith(("https://", "http://")):
                    continue
                path, _, section = url.partition("#")
                target = (doc.parent / path).resolve() if path else doc
                self.assertTrue(target.exists(), f"{doc.name} links to missing {url}")
                if doc.is_relative_to(SKILL_DIR):
                    self.assertTrue(target.is_relative_to(SKILL_DIR), f"{doc.name} links outside the skill to {url}")
                links[doc].add(target)
                if section:
                    headings = re.findall(r"(?m)^#+ (.*)$", target.read_text(encoding="utf-8"))
                    self.assertIn(section, [h.lower().replace(" ", "-") for h in headings])
        seen, pending = set(), {SKILL_DIR / "SKILL.md"}
        while pending:
            path = pending.pop()
            seen.add(path)
            pending.update(links.get(path, set()) - seen)
        self.assertFalse(set(guides) - seen)

    def test_reproducible_build(self):
        with tempfile.TemporaryDirectory() as work:
            first = list(package(Path(work) / "first"))
            other = list(package(Path(work) / "other"))
            self.assertEqual(len(first), 3)
            for original, repeat in zip(first, other):
                self.assertEqual(original.read_bytes(), repeat.read_bytes())

    def test_openai_listing(self):
        plugin = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(plugin["$schema"], "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json")
        self.assertEqual(plugin["name"], NAME)
        self.assertEqual(plugin["version"], version())
        self.assertEqual(plugin["license"], "MIT")
        listing = plugin["extensions"]["com.openai"]["interface"]
        self.assertEqual(listing["developerName"], plugin["author"]["name"])
        self.assertEqual(listing["category"], "Developer Tools")
        for field, limit in (("displayName", 30), ("shortDescription", 30),
                             ("longDescription", 4000), ("developerName", 80)):
            self.assertTrue(listing[field].strip())
            self.assertLessEqual(len(listing[field]), limit)
        prompts = listing["defaultPrompt"]
        self.assertLessEqual(len(prompts), 3)
        self.assertEqual(len(prompts), len(set(prompts)))
        for prompt in prompts:
            self.assertTrue(0 < len(prompt) <= 128 and "@" not in prompt)

    def test_openai_package_matches_standalone_skill(self):
        with tempfile.TemporaryDirectory() as work:
            runtime, _, plugin = package(Path(work))
            self.assertEqual(plugin.name, f"{NAME}-v{version()}-openai.zip")
            with ZipFile(runtime) as standalone, ZipFile(plugin) as archive:
                self.assertIsNone(archive.testzip())
                expected = {"plugin.json", "assets/logo.png"}
                expected.update(f"skills/{name}" for name in standalone.namelist())
                self.assertCountEqual(archive.namelist(), expected)
                for name in standalone.namelist():
                    self.assertEqual(archive.read(f"skills/{name}"), standalone.read(name))
                manifest = archive.read("plugin.json")
                self.assertEqual(manifest, (ROOT / "plugin.json").read_bytes())
                listing = json.loads(manifest)["extensions"]["com.openai"]["interface"]
                for field in ("composerIcon", "logo"):
                    self.assertEqual(listing[field], "./assets/logo.png")
                self.assertEqual(archive.read("assets/logo.png"), (ROOT / "assets/logo.png").read_bytes())

    def test_installable_and_source_packages(self):
        with tempfile.TemporaryDirectory() as work:
            runtime, source, _ = package(Path(work))
            for path in (runtime, source):
                with ZipFile(path) as archive:
                    self.assertIsNone(archive.testzip())
                    names = set(archive.namelist())
                    self.assertTrue(all(name.startswith(NAME + "/") for name in names))
                    self.assertIn(f"{NAME}/LICENSE", names)
                    if path == runtime:
                        self.assertEqual(names, {f"{NAME}/{file}" for file in RUNTIME})
                        archive.extractall(work)
                    else:
                        self.assertNotIn(f"{NAME}/SKILL.md", names)
                        self.assertIn(f"{NAME}/plugin.json", names)
                        for file in RUNTIME:
                            self.assertIn(f"{NAME}/skills/{NAME}/{file}", names)
                        self.assertIn(f"{NAME}/CONTRIBUTING.md", names)
                        readme = archive.read(f"{NAME}/README.md").decode("utf-8")
                        for url in document_urls(readme):
                            if url.startswith("assets/"):
                                self.assertIn(f"{NAME}/{url}", names)
                        for file in ("docs/search.md", "shared/transport.py", "services/stock/client.py"):
                            self.assertIn(f"{NAME}/examples/warehouse/{file}", names)
                        self.assertIn(f"{NAME}/evals/files/starter/spec.md", names)
                        self.assertIn(f"{NAME}/.github/workflows/validate.yml", names)
            script = Path(work) / NAME / "scripts/render_report.py"
            result = subprocess.run([sys.executable, "-B", str(script)], cwd=work, check=True,
                                    input=(ROOT / "examples/audit.json").read_bytes(), capture_output=True)
            self.assertEqual(result.stdout.decode().splitlines(),
                             (ROOT / "examples/audit.md").read_text(encoding="utf-8").splitlines())
