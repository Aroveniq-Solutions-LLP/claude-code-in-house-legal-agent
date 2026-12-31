#!/usr/bin/env python3
"""Build a Claude Code plugin bundle from the project-local .claude components."""

import argparse
import json
import shutil
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "dist" / "in-house-legal-counsel-agent"


def build(output):
    if output.exists():
        raise FileExistsError(
            "Output already exists; choose a new path or inspect it first: " + str(output)
        )

    required = [
        ROOT / ".claude" / "agents",
        ROOT / ".claude" / "skills",
        ROOT / ".claude-plugin" / "plugin.json",
        ROOT / "scripts" / "guard_command.py",
        ROOT / "scripts" / "check_sources.py",
        ROOT / "schemas",
        ROOT / "legal_knowledge" / "metadata",
        ROOT / "legal_knowledge" / "pdfs",
        ROOT / "evals" / "cases",
    ]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise FileNotFoundError("Required plugin inputs missing: " + ", ".join(missing))

    output.mkdir(parents=True)
    shutil.copytree(ROOT / ".claude" / "agents", output / "agents")
    shutil.copytree(ROOT / ".claude" / "skills", output / "skills")
    shutil.copytree(ROOT / "evals" / "cases", output / "evals" / "cases")
    shutil.copytree(ROOT / ".claude-plugin", output / ".claude-plugin")
    shutil.copytree(ROOT / "schemas", output / "schemas")
    shutil.copytree(ROOT / "checklists", output / "checklists")
    metadata_output = output / "legal_knowledge" / "metadata"
    metadata_output.mkdir(parents=True)
    for metadata_file in (
        "document_registry.json",
        "version_history.json",
        "certification_sources.json",
        "update_log.md",
    ):
        shutil.copy2(
            ROOT / "legal_knowledge" / "metadata" / metadata_file,
            metadata_output / metadata_file,
        )
    for category in ("india", "international", "application_security"):
        pdf_dir = output / "legal_knowledge" / "pdfs" / category
        pdf_dir.mkdir(parents=True)
        marker = ROOT / "legal_knowledge" / "pdfs" / category / ".gitkeep"
        if marker.is_file():
            shutil.copy2(marker, pdf_dir / ".gitkeep")
    (output / "scripts").mkdir()
    shutil.copy2(ROOT / "scripts" / "guard_command.py", output / "scripts" / "guard_command.py")
    shutil.copy2(ROOT / "scripts" / "check_sources.py", output / "scripts" / "check_sources.py")
    for document in (
        "CLAUDE.md",
        "COMPLIANCE_SCOPE.md",
        "PRODUCT_REQUIREMENTS.md",
        "SYSTEM_ARCHITECTURE.md",
        "DATA_INVENTORY.md",
        "SECURITY_REQUIREMENTS.md",
        "LICENSE",
    ):
        shutil.copy2(ROOT / document, output / document)

    hooks = {
        "hooks": {
            "PreToolUse": [
                {
                    "matcher": "Bash|PowerShell",
                    "hooks": [
                        {
                            "type": "command",
                            "command": 'python "${CLAUDE_PLUGIN_ROOT}/scripts/guard_command.py"',
                        }
                    ],
                }
            ]
        }
    }
    (output / "hooks").mkdir()
    (output / "hooks" / "hooks.json").write_text(
        json.dumps(hooks, indent=2) + "\n", encoding="utf-8"
    )
    (output / "README.md").write_text(
        "# In-house Legal Counsel Agent plugin\n\n"
        "Local-first scaffold for source-grounded legal Q&A and scoped compliance review. "
        "Legal PDFs are deliberately excluded from the bundle; entries in "
        "`legal_knowledge/metadata/` are unapproved "
        "source leads until reviewed. Read `CLAUDE.md` and `SECURITY_REQUIREMENTS.md` before "
        "use. This plugin is decision support only and requires human legal/security review.\n",
        encoding="utf-8",
    )
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        output = build(args.output.resolve())
    except (OSError, ValueError) as error:
        print("Plugin packaging failed: " + str(error), file=sys.stderr)
        return 1
    print("Plugin bundle created: " + str(output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
