# ⚠️ Third-Party / Unaudited Plugins

The plugins in this directory are **vendored third-party code** (ported from the
Pwnagotchi ecosystem — see `docs/PLUGINS_CREDITS.md`). They are **NOT audited** to
MoMo's security standards.

Known issues in some files:
- `os.system(...)` and `subprocess(..., shell=True)` with interpolated values →
  **command injection** if given untrusted input.
- Bare `except:` blocks that swallow errors.

## Rules

- **Treat as untrusted.** Only enable a plugin you have read and trust.
- Do **not** feed untrusted/remote input to these plugins.
- The core loader (`momo/core/plugin.py`) refuses plugins from **world-writable**
  directories/files, but does not vet plugin logic.
- New plugins should follow first-party conventions: argument-list subprocess calls
  (no `shell=True`), explicit exception handling, and input validation.

See `docs/SECURITY.md` → "Third-Party Plugins" for the full policy.
