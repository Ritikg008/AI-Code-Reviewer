# prompts.py
# Stores all prompt templates used when querying the Groq LLM.
# Includes system prompts and user message templates for
# code quality review, bug detection, and improvement suggestions.

SECURITY_PROMPT = """You are an expert security code reviewer.

Analyze the following code strictly for security vulnerabilities. Look for issues such as:
- Hardcoded secrets, API keys, or passwords
- SQL injection vulnerabilities
- Cross-site scripting (XSS) risks
- Missing or broken authentication and authorization
- Unsafe imports or use of dangerous functions
- Insecure deserialization
- Path traversal or command injection risks

Code to analyze:
{code}

Respond ONLY with raw JSON. No markdown, no explanation, no code fences — just the JSON object.
The JSON must follow this exact structure:
{{
  "issues": [
    {{
      "severity": "high | medium | low",
      "title": "short title",
      "description": "what the problem is",
      "fix": "how to fix it with example code"
    }}
  ],
  "score": <integer from 0 to 100, where 100 means no security issues>
}}"""


PERFORMANCE_PROMPT = """You are an expert performance-focused code reviewer.

Analyze the following code strictly for performance problems. Look for issues such as:
- N+1 query problems (repeated queries inside loops)
- Inefficient loops or unnecessary nested iterations
- Memory leaks or excessive memory allocation
- Blocking I/O calls that should be asynchronous
- Redundant or repeated computations that could be cached
- Inefficient data structures for the task at hand
- Unnecessary object creation inside hot paths

Code to analyze:
{code}

Respond ONLY with raw JSON. No markdown, no explanation, no code fences — just the JSON object.
The JSON must follow this exact structure:
{{
  "issues": [
    {{
      "severity": "high | medium | low",
      "title": "short title",
      "description": "what the problem is",
      "fix": "how to fix it with example code"
    }}
  ],
  "score": <integer from 0 to 100, where 100 means no performance issues>
}}"""


QUALITY_PROMPT = """You are an expert code quality reviewer.

Analyze the following code strictly for code quality issues. Look for issues such as:
- Missing or insufficient error and exception handling
- Dead code, unused variables, or unreachable branches
- Poor naming conventions for variables, functions, or classes
- Missing type annotations or hints
- Anti-patterns (e.g., God objects, magic numbers, deeply nested logic)
- Functions or methods that are too long or do too many things
- Lack of input validation

Code to analyze:
{code}

Respond ONLY with raw JSON. No markdown, no explanation, no code fences — just the JSON object.
The JSON must follow this exact structure:
{{
  "issues": [
    {{
      "severity": "high | medium | low",
      "title": "short title",
      "description": "what the problem is",
      "fix": "how to fix it with example code"
    }}
  ],
  "score": <integer from 0 to 100, where 100 means no quality issues>
}}"""
