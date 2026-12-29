# Tools inventory: skills and tool servers

- Load a matching installed skill before improvising. The skill router names the top two for each message.
- Keep a manifest of installed skills and tool servers: source, licence and last use. Without one, an audit of
  what is installed is slow and guesswork.
- Switch off servers that fail to connect or are rarely used; enable them per project instead.
- Every loaded description costs starting context on every step (`references/token-economy.md`). Prune what is
  unused, measured over a window (for example 21 days), and park the rest as files with a one-command reinstall.
- A skill folder name must match the `name` in its frontmatter.
- A new paid or quota-limited tool runs on one project for about a week before it becomes the default.
