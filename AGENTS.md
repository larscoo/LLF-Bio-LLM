# Windows-compatible file naming

Use Windows-compatible file and directory names for all future work, including
smoke-test outputs, snapshots, archives, and temporary artifacts committed to Git.

- Do not use `< > : " / \ | ? *` or control characters in a path component.
- Do not end a file or directory name with a space or a dot.
- Avoid Windows device names, case-insensitively and even with extensions:
  `CON`, `PRN`, `AUX`, `NUL`, `COM1` through `COM9`, and `LPT1` through `LPT9`
  (including the superscript-digit variants).
- Do not create paths that differ only by letter case.
- Keep names short and directory nesting shallow. Aim for repository-relative
  paths of at most 150 characters; check the full Windows checkout path as well.
  The usual 260-character Windows path limit includes the checkout location,
  separators, and the terminating null character, so a relative-path target alone
  does not guarantee compatibility with every checkout location.
- Before generating large smoke-test packages or copied evidence trees, check
  their resulting path lengths. Prefer short deterministic identifiers where
  supported by the existing artifact format.
- Preserve scientific artifact contents and provenance. If a rename affects a
  recorded path, identify that dependency explicitly; do not silently rewrite
  historical manifests or experiment records.
