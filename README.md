# 🤖 AI Code Reviewer
<img width="1917" height="1008" alt="Screenshot 2026-07-15 153029" src="https://github.com/user-attachments/assets/2279a26c-bba8-4eb3-88f1-c227697daa8e" />
<img width="1917" height="1025" alt="Screenshot 2026-07-15 153021" src="https://github.com/user-attachments/assets/c674d50c-987c-4562-ba80-24b949e28e99" />
<img width="1917" height="1008" alt="Screenshot 2026-07-15 153014" src="https://github.com/user-attachments/assets/bf7785b4-722d-43b0-adb5-48b3b7b132bc" />


An AI-powered code review application built with **Python, Streamlit, and Groq Llama 3.3** that performs multi-pass code analysis to identify **security vulnerabilities**, **performance bottlenecks**, and **code quality issues**.

The application supports analyzing **public GitHub repositories** as well as **pasted code snippets**, providing structured feedback with severity levels, suggested fixes, an overall quality score, and a downloadable Markdown report.

---

## Features

- Analyze public GitHub repositories
- Review pasted code snippets
- Three-pass AI analysis:
  -  Security
  -  Performance
  -  Code Quality
- Overall code quality score
- Severity-based issue reporting
- AI-generated fix suggestions
- Downloadable Markdown report
- Simple and interactive Streamlit UI

---

## Tech Stack

- Python
- Streamlit
- Groq API
- Llama 3.3
- GitHub API
- Requests

---

## Project Structure

```
AI-Code-Reviewer/
│
├── app.py                 # Streamlit frontend
├── github_fetcher.py      # Fetches repository code
├── groq_agent.py          # AI analysis pipeline
├── prompts.py             # Analysis prompts
├── requirements.txt
├── .gitignore
└── README.md
```

---

##  Installation

Clone the repository

```bash
git clone https://github.com/Ritikg008/AI-Code-Reviewer.git
cd AI-Code-Reviewer
```

Create a virtual environment

```bash
python -m venv venv
```

Activate the environment

**Windows**

```bash
venv\Scripts\activate
```

**Linux/macOS**

```bash
source venv/bin/activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Run the application

```bash
streamlit run app.py
```

Enter your **Groq API Key** in the sidebar to start analyzing code.

---

## How It Works

1. Choose **GitHub Repository** or **Paste Code**.
2. Provide the repository URL or source code.
3. The application performs three AI-powered review passes:
   - Security Analysis
   - Performance Analysis
   - Code Quality Analysis
4. Displays issues with severity levels and recommended fixes.
5. Generates an overall quality score.
6. Export the review as a Markdown report.

---





## 🔮 Future Improvements

- Pull Request review
- Multi-language support
- Repository file explorer
- AST-based static analysis
- Docker deployment
- CI/CD integration
- Multi-agent review pipeline

---

## 👨‍💻 Author

**Ritik Goriya**

GitHub: https://github.com/Ritikg008
