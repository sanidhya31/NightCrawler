"""Build the NightCrawler Agent Plugins ZIP for a selected, stable public origin."""

import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent


def build(origin, publisher, email, output, demo_url=None):
    origin = origin.rstrip("/")
    parsed = urlsplit(origin)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.netloc != parsed.hostname
            or parsed.path or parsed.query or parsed.fragment):
        raise ValueError("Use a bare HTTPS origin, such as https://archive.your-domain.com.")
    if not publisher.strip() or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Provide the verified publisher name and an active support email.")
    if demo_url and (urlsplit(demo_url).scheme != "https" or not urlsplit(demo_url).hostname):
        raise ValueError("Use an HTTPS URL for the reviewer-accessible walkthrough.")

    manifest = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
    manifest["author"] = {"name": publisher, "email": email, "url": origin}
    manifest["homepage"] = origin
    openai = manifest["extensions"]["com.openai"]
    openai["interface"].update({
        "developerName": publisher,
        "websiteURL": origin + "/",
        "supportURL": origin + "/support",
        "privacyPolicyURL": origin + "/privacy",
        "termsOfServiceURL": origin + "/terms",
    })
    if demo_url:
        openai["review"]["demo_recording_url"] = demo_url

    mcp = {
        "$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
        "mcpServers": {
            "nightcrawler-archive": {
                "type": "streamable-http",
                "url": origin + "/mcp",
                "extensions": {
                    "com.openai": {
                        "auth": {"type": "oauth", "client": {"mode": "dcr"}, "baseScopes": ["archive"]},
                    },
                },
            },
        },
    }
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as package:
        for name, body in (("plugin.json", manifest), ("mcp.json", mcp)):
            package.writestr(name, json.dumps(body, indent=2, ensure_ascii=False) + "\n")
        package.write(ROOT / "skills/set-up-archive/SKILL.md", "skills/set-up-archive/SKILL.md")
        package.write(ROOT / "assets/archive.png", "assets/archive.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--publisher", required=True)
    parser.add_argument("--support-email", required=True)
    parser.add_argument("--demo-url")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        build(args.origin, args.publisher, args.support_email, args.output, args.demo_url)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
