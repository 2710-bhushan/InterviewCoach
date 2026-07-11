import os
import re
import csv
import io
from flask import Flask, render_template, request, jsonify, Response

app = Flask(__name__)
app.config['SECRET_KEY'] = 'interview-feedback-key-444'

# Predefined Lexicon for Sentiment
POSITIVE_WORDS = {
    'confident', 'achieved', 'growth', 'leader', 'leadership', 'passion', 'passionate',
    'solve', 'resolved', 'improved', 'increased', 'learned', 'teamwork', 'collaborated',
    'success', 'successful', 'managed', 'designed', 'delivered', 'skills', 'strive',
    'opportunity', 'goals', 'positive', 'impact', 'initiative', 'optimized', 'spearheaded'
}

NEGATIVE_WORDS = {
    'fail', 'failed', 'difficult', 'nervous', 'weakness', 'bad', 'hate', 'worry', 'worried',
    'problem', 'stuck', 'error', 'mistake', 'poor', 'issue', 'unable', 'slow', 'struggle',
    'struggled', 'stress', 'stressed', 'blame'
}

FILLER_WORDS = ['um', 'like', 'uh', 'you know', 'basically', 'actually', 'literally']

# Predefined Questions (Mutable in-memory for MLOps calibration)
QUESTIONS = {
    'intro': {
        'question': 'Tell me about yourself and your background.',
        'keywords': ['education', 'degree', 'experience', 'projects', 'skills', 'career', 'interest', 'university']
    },
    'strength': {
        'question': 'What are your key professional strengths?',
        'keywords': ['leadership', 'collaboration', 'problem-solving', 'adaptability', 'communication', 'technical', 'analytical']
    },
    'conflict': {
        'question': 'Describe a difficult challenge you faced and how you handled it.',
        'keywords': ['resolved', 'challenge', 'team', 'communicated', 'learned', 'solution', 'overcame', 'compromise']
    }
}

# Helper: Lexical sentiment analysis
def analyze_lexical_sentiment(words):
    pos_count = sum(1 for w in words if w in POSITIVE_WORDS)
    neg_count = sum(1 for w in words if w in NEGATIVE_WORDS)
    total = pos_count + neg_count
    if total == 0:
        return 50.0
    return round((pos_count / total) * 100, 1)

# Helper: Count filler words
def count_fillers(text):
    text_lower = text.lower()
    counts = {}
    total_fillers = 0
    for filler in FILLER_WORDS:
        pattern = r'\b' + re.escape(filler) + r'\b'
        matches = len(re.findall(pattern, text_lower))
        if matches > 0:
            counts[filler] = matches
            total_fillers += matches
    return counts, total_fillers

def evaluate_transcript(transcript, question_key):
    q_data = QUESTIONS.get(question_key)
    if not q_data:
        return None, "Invalid question selection."

    clean_text = transcript.lower()
    words = re.findall(r'\b[a-z]{3,15}\b', clean_text)
    total_words = len(words)

    if total_words < 10:
        return None, "Transcript too short."

    filler_counts, total_fillers = count_fillers(transcript)
    filler_ratio = (total_fillers / total_words) * 100
    sentiment_score = analyze_lexical_sentiment(words)

    matched_keywords = []
    for kw in q_data['keywords']:
        if kw in clean_text or any(kw[:5] in w for w in words if len(w) > 5):
            matched_keywords.append(kw)
    
    relevance_score = round((len(matched_keywords) / len(q_data['keywords'])) * 100, 1)

    # Score penalty
    filler_penalty = max(0, (filler_ratio - 2.0) * 5)
    overall_score = round((relevance_score * 0.5) + (sentiment_score * 0.5) - filler_penalty, 1)
    overall_score = min(max(overall_score, 10.0), 100.0)

    recommendations = []
    if total_fillers > 3:
        recommendations.append("High filler word frequency. Try slowing down and pausing when thinking.")
    if relevance_score < 50.0:
        recommendations.append(f"Incomplete answer. Try to touch upon key concepts like: {', '.join(q_data['keywords'][:4])}.")
    if sentiment_score < 45.0:
        recommendations.append("The tone seems slightly negative. Try emphasizing proactive verbs.")
    if total_words < 40:
        recommendations.append("Your response is brief. Elaborate further using the STAR method.")

    if not recommendations:
        recommendations.append("Excellent delivery! Your answer is rich in relevant industry vocabulary.")

    return {
        'overall_score': overall_score,
        'sentiment_score': sentiment_score,
        'relevance_score': relevance_score,
        'filler_counts': filler_counts,
        'total_fillers': total_fillers,
        'total_words': total_words,
        'matched_keywords': [kw.upper() for kw in matched_keywords],
        'recommendations': recommendations
    }, None

# Routes
@app.route('/')
def index():
    return render_template('index.html', questions=QUESTIONS)

@app.route('/analyze', methods=['POST'])
def analyze():
    transcript = request.form.get('transcript', '')
    question_key = request.form.get('question_id', '')

    if not transcript or not question_key:
        return jsonify({'error': 'Transcript text or question selection is missing.'}), 400

    res, err = evaluate_transcript(transcript, question_key)
    if err:
        return jsonify({'error': err}), 400

    return jsonify(res)

# Calibrate question keywords (MLOps endpoint)
@app.route('/mlops/calibrate', methods=['POST'])
def mlops_calibrate():
    q_key = request.form.get('question_id', '')
    keywords_raw = request.form.get('keywords', '')
    
    if q_key not in QUESTIONS or not keywords_raw:
        return jsonify({'error': 'Invalid question ID or empty keywords.'}), 400
        
    keywords = [kw.strip().lower() for kw in keywords_raw.split(',') if kw.strip()]
    QUESTIONS[q_key]['keywords'] = keywords
    
    return jsonify({
        'success': True,
        'keywords': QUESTIONS[q_key]['keywords']
    })

# Batch evaluate transcripts CSV
@app.route('/mlops/batch-upload', methods=['POST'])
def mlops_batch_upload():
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded.'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file.'}), 400
        
    try:
        stream = io.StringIO(file.stream.read().decode("UTF8"), newline=None)
        csv_reader = csv.reader(stream)
        
        output = io.StringIO()
        csv_writer = csv.writer(output)
        csv_writer.writerow(['Question ID', 'Transcript Text', 'Overall Score (%)', 'Sentiment (%)', 'Fillers Count'])
        
        for row in csv_reader:
            if not row or row[0].lower().startswith('question'):
                continue
            q_id = row[0].strip()
            text = row[1].strip()
            
            res, err = evaluate_transcript(text, q_id)
            if err:
                csv_writer.writerow([q_id, text, '0.0', '0.0', 'Err: ' + err])
                continue
                
            csv_writer.writerow([q_id, text, res['overall_score'], res['sentiment_score'], res['total_fillers']])
            
        output.seek(0)
        return Response(
            output.getvalue(),
            mimetype="text/csv",
            headers={"Content-disposition": "attachment; filename=batch_interview_feedback.csv"}
        )
        
    except Exception as e:
        return jsonify({'error': f"Failed to parse CSV: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5016)
