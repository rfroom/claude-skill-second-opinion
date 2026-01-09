# Claude Skill: Second Opinion

A Claude Code skill that lets you get additional perspectives from other AI assistants (Gemini CLI and OpenAI Codex CLI) without leaving your Claude Code session.

## What It Does

- **Second Opinion** - Query Google's Gemini CLI
- **Third Opinion** - Query OpenAI's Codex CLI
- **All Opinions** - Query both and compare responses

Perfect for code reviews, architecture decisions, debugging, and getting diverse perspectives on technical problems.

## Installation

### Prerequisites

You need at least one of these CLI tools installed:

- **Gemini CLI**: https://github.com/google-gemini/gemini-cli
- **Codex CLI**: https://github.com/openai/codex

### Install the Skill

Copy the `.claude/skills/second-opinion` directory to your project's `.claude/skills/` folder:

```bash
# Clone this repo
git clone https://github.com/rfroom/claude-skill-second-opinion.git

# Copy the skill to your project
cp -r claude-skill-second-opinion/.claude/skills/second-opinion /path/to/your/project/.claude/skills/
```

Or for global installation (available in all projects):

```bash
cp -r claude-skill-second-opinion/.claude/skills/second-opinion ~/.claude/skills/
```

## Usage

The skill triggers automatically on natural language phrases:

### Get a Second Opinion (Gemini)

```
"get a second opinion on this code"
"ask gemini about this approach"
"what does gemini think?"
```

### Get a Third Opinion (Codex)

```
"get a third opinion"
"ask codex about this"
"what does codex think?"
```

### Get All Opinions

```
"get all opinions on this architecture"
"ask both about this solution"
```

## Examples

### Code Review

```
You: Here's my sorting implementation. Get a second opinion on it.

Claude: [Queries Gemini with your code and provides their analysis]
```

### Architecture Decision

```
You: I'm deciding between REST and GraphQL for this API. Get all opinions.

Claude: [Queries both Gemini and Codex, then synthesizes their perspectives with its own]
```

### Debugging Help

```
You: This function throws an intermittent error. Ask codex what might be wrong.

Claude: [Queries Codex with the code and error context]
```

## How It Works

1. Claude detects trigger phrases in your message
2. Formulates a query with relevant context from your conversation
3. Executes the appropriate CLI command(s)
4. Presents responses with clear attribution
5. Compares perspectives and highlights agreements/disagreements

## File Structure

```
.claude/skills/second-opinion/
├── SKILL.md              # Skill definition and instructions
└── scripts/
    └── query_ai.py       # Helper script for querying AIs
```

## Configuration

### CLI Commands

```bash
# Gemini
gemini -o text "YOUR_QUESTION"

# Codex
codex exec --dangerously-bypass-approvals-and-sandbox -o /tmp/codex_response.txt "YOUR_QUESTION"
```

### Timeout and Retry Settings

Default timeout: 120 seconds per query (max: 300 seconds)
Default retries: 2 (max: 5)

Configure via command-line options:
```bash
python scripts/query_ai.py gemini "question" --timeout 180 --retries 3
```

Or via environment variables:
```bash
export SECOND_OPINION_TIMEOUT=180
export SECOND_OPINION_RETRIES=3
```

### Error Handling

The script automatically retries on transient failures (timeouts, rate limits, network errors) with exponential backoff.

## Contributing

Contributions welcome! Please feel free to submit a Pull Request.

## License

MIT License - see [LICENSE](LICENSE) for details.

## Author

Created for use with [Claude Code](https://claude.ai/code) by Anthropic.
