# AI Interview Feedback System

An NLP coaching application designed to analyze student practice interview transcripts. It evaluates professional vocabulary relevance, counts speech fillers (um, like, uh, basically), and measures tone confidence indices.

## Features

- **Lexical Pacing Analyzer:** Identifies and counts occurrences of seven common filler words/phrases to evaluate pacing ratios.
- **Tone Sentiment Scorer:** Employs a positive/negative lexical count comparison engine to score response confidence indices.
- **Keyword Relevance Evaluator:** Assesses whether the candidate used specific target industry terms based on the question (STAR framework).
- **Radial Performance Gauge:** Displays a Chart.js style conic ring overall score based on combined pacing, relevance, and tone scores.
- **One-click Sample Loaders:** Instantly copies strong, professional answers or filler-heavy responses to test analysis metrics.

## Tech Stack

- **Backend:** Python 3, Flask.
- **Frontend:** HTML5, CSS3 (radial conic gauge charts, grid stats, dark layout), JavaScript (fetch calls, string copy utilities), Boxicons.

## Setup & Running

1. Open your terminal in this directory (`7-interview-feedback`).
2. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
3. Start the application:
   ```bash
   python app.py
   ```
4. Open your browser to `http://127.0.0.1:5016`.
