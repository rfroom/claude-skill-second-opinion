---
name: second-opinion
description: Get a second opinion from Gemini CLI or a third opinion from Codex CLI. Use when user says "get a second opinion" (queries Gemini), "get a third opinion" (queries Codex), or "get all opinions" (queries both). Also triggers on "ask gemini", "ask codex", "what does gemini think", "what does codex think".
allowed-tools: Bash, Read
---

# Second Opinion - Multi-AI Consultation

Get additional perspectives from other AI assistants:
- **Second Opinion** = Query Gemini CLI (Google)
- **Third Opinion** = Query Codex CLI (OpenAI)
- **All Opinions** = Query both

## Prerequisites

Install at least one of these CLI tools:
- Gemini CLI: https://github.com/google-gemini/gemini-cli
- Codex CLI: https://github.com/openai/codex

## Trigger Phrases

| Phrase | Action |
|--------|--------|
| "get a second opinion" | Query Gemini |
| "ask gemini" | Query Gemini |
| "what does gemini think" | Query Gemini |
| "get a third opinion" | Query Codex |
| "ask codex" | Query Codex |
| "what does codex think" | Query Codex |
| "get all opinions" | Query both |
| "ask both" | Query both |

## How to Query

### Gemini CLI (Second Opinion)
```bash
gemini -o text "YOUR_QUESTION_HERE"
```

### Codex CLI (Third Opinion)
```bash
codex exec --dangerously-bypass-approvals-and-sandbox -o /tmp/codex_response.txt "YOUR_QUESTION_HERE" && cat /tmp/codex_response.txt
```

## Instructions

When the user asks for opinions:

1. **Determine which AI(s) to query**:
   - "second opinion" or "gemini" -> Query Gemini only
   - "third opinion" or "codex" -> Query Codex only
   - "all opinions" or "both" -> Query both AIs

2. **Formulate the query**:
   - Include relevant context from the current conversation
   - Be specific about what needs evaluation
   - If about code, include the relevant code snippet

3. **Execute the query** using the bash commands above

4. **Present the response**:
   - Clearly label which AI provided each response
   - Summarize key points
   - Compare with your own analysis
   - Highlight agreements and disagreements

## Example Usage

### Getting a Second Opinion (Gemini)
User: "I wrote this sorting algorithm, get a second opinion on it"

Action: Query Gemini with the code and ask for review

```bash
gemini -o text "Review this sorting algorithm for correctness and efficiency:

def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n-i-1):
            if arr[j] > arr[j+1]:
                arr[j], arr[j+1] = arr[j+1], arr[j]
    return arr
"
```

### Getting a Third Opinion (Codex)
User: "get a third opinion on whether I should use async/await here"

Action: Query Codex with the context and question

```bash
codex exec --dangerously-bypass-approvals-and-sandbox -o /tmp/codex_response.txt "Should I use async/await for this database query pattern? Here's the current code: [code]. Consider performance and maintainability." && cat /tmp/codex_response.txt
```

### Getting All Opinions
User: "get all opinions on this architecture decision"

Action: Query both Gemini and Codex, then compare their responses

## Best Practices

1. **Be specific**: Include the exact code or decision needing review
2. **Provide context**: What problem are you solving? What constraints exist?
3. **Ask focused questions**: One topic per query
4. **Compare all perspectives**: Your analysis + second + third opinions
5. **Synthesize**: Identify common themes and notable disagreements
