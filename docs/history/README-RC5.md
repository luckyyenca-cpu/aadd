# AADD 5.0 Core Complete RC5
Cumulative RC4 upgrade. Python 3.10+, Git. Preview: `python install.py PROJECT --upgrade`; apply after review: `python install.py PROJECT --upgrade --apply`. Disable old competing AADD skills manually after backup.

## Skill discovery
`/aadd-v5 discover`, `evaluate`, `install-skill`, `update-skills`, `tools` are AI workflows, not automatic package manager commands. Use the new module `skill-discovery.md`. Stage reviewed candidates outside active roots. Record upstream immutable revision and license separately. From project root:
```
python .aadd/runtime/skill_registry.py PATH_TO_STAGED_SKILL
python .aadd/runtime/skill_registry.py PATH_TO_STAGED_SKILL --compare PATH_TO_SAVED_MANIFEST
python .aadd/runtime/skill_audit.py --root .
```
Save first JSON output externally for comparison. Manifest checks content changes, not authenticity or safety. No network, installation or execution of candidate code. Review all files and dependencies; human approves exact revision and destination. Existing external tools remain separately installed.

## Enforcement
`enforce.py` now accepts `--base TRUSTED_COMMIT` to include committed changes since a trusted baseline as well as working tree changes. Other RC4 arguments remain required. CI must supply a protected baseline, policy hash and trusted runner; local evidence is not signed. No automatic deployment. See README-RC4.md for inherited workflow.

## Limitations
No automatic discovery/download/install/update, semantic conflict detection, signed evidence, scanner report parser or trusted CI enforcement. No Windows/macOS or live AI/scanner validation performed. Candidate inspection is not a sandbox and assumes a stable local directory; do not inspect concurrently modified or untrusted mounted trees. No project-specific skills included.
