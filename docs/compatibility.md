# Compatibility and evidence

| Component | Requirements | Validated behavior | Limits |
| --- | --- | --- | --- |
| Skill discovery | Agent Skills manifests | Two distinct names with YAML frontmatter, bilingual descriptions and optional OpenAI interface metadata | Ranking and implicit activation depend on the host |
| CLI installation | Node.js 22.20+, npm, Git and `skills@1.12.2` | Isolated personal installations for Claude Code, Codex and Cursor, plus a Codex project installation. Compared both skills and ran each installed demo | No authenticated agent sessions tested. Other clients need independent verification |
| `secure-code` | Reader for Markdown and relative references | Standalone guardrails and report template | No scanner or background process |
| `security-audit` (Go) | [Windows x64 or Linux x86-64 executable](go.md) or Go 1.25+ for a source build | Automatic inventory and control routing, terminal progress, supervised review, evidence, checkpoints and retest | Separate JSON storage. Optional OpenAI or Ollama prioritization tested with simulated responses. Scenario analysis stays in Python |
| `security-audit` (Python) | Linux, Python 3.10+ with SQLite and a private state directory for persistent use | Synthetic workflow, evidence, checkpoints and separate remediation progress | Single host, supervised review |
| Optional local adapters | Bash, Bubblewrap and the applicable tool with local data | Shell syntax, help and handling of unavailable tools | No live tool or service validation in distribution tests |
| Language profiles | Authorized filenames and supporting evidence | Go, Rust, Kotlin, Java, JavaScript, TypeScript, Python and PHP routing with synthetic examples | No compilation or language server |
| Agent plugins | Host with support for the packaged manifest | Manifest checked against schema 1.0.0 and the packaged demo exercised | Public listing requires separate review |

The Python engine uses its standard library. CI and the package checks may use additional validation tools. No hosted LLM, MCP server, third-party database or API key is required by the demonstration. See the [test results](../RESULTADOS.md) and [known gaps](../CHECKLIST.md).

## Selecting an agent

The [Agent Skills specification](https://agentskills.io/specification) defines the common file format. A successful file copy confirms the installation layout. It cannot confirm that every agent selects the right instructions, runs local scripts or can preserve a database across sessions. Check the host's permissions and explicitly invoke a skill first.
