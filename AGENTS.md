# NightCrawler installation

When a user asks to install NightCrawler, install the complete skill for their own local assistant user so it is available in future chats. A clone alone is only the first step. In Codex, run `python3 scripts/package_skill.py --install-for codex`. In Claude Code, run `python3 scripts/package_skill.py --install-for claude`. Use the assistant's bundled Python if needed. Ask only for permissions the host requires and verify that the installed directory contains `SKILL.md`, `references/`, and `scripts/`.

Use the project copy when a user expressly asks for a project-only install. If the current host cannot access the user's local skills directory, explain which host or permission is needed. A shared chat does not install a local skill on another person's machine. Keep résumés, tracker data, and provider credentials in each user's authorized storage. After installation, tell the user the shortcut for their assistant and continue any setup they requested.
