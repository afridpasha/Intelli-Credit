import os
import sys
from pathlib import Path

backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename
import requests
from datetime import datetime

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = Path(__file__).parent / 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024
app.config['ALLOWED_EXTENSIONS'] = {'pdf', 'csv', 'xlsx', 'xls', 'png', 'jpg', 'jpeg'}

app.config['UPLOAD_FOLDER'].mkdir(exist_ok=True)

BACKEND_URL = "http://localhost:8000"

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/document-ingestion')
def document_ingestion():
    return render_template('document_ingestion.html')

@app.route('/appraisal')
def appraisal():
    return render_template('appraisal.html')

@app.route('/gst-forensics')
def gst_forensics():
    return render_template('gst_forensics.html')

@app.route('/demo-cases')
def demo_cases():
    return render_template('demo_cases.html')

@app.route('/api/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{timestamp}_{filename}"
        filepath = app.config['UPLOAD_FOLDER'] / filename
        file.save(filepath)
        return jsonify({'success': True, 'filepath': str(filepath), 'filename': filename})
    
    return jsonify({'error': 'Invalid file type'}), 400

@app.route('/api/appraisal', methods=['POST'])
def run_appraisal():
    try:
        data = request.json
        response = requests.post(f"{BACKEND_URL}/api/appraisal", json=data, timeout=300)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/gst-forensics', methods=['POST'])
def run_gst_forensics():
    try:
        data = request.json
        response = requests.post(f"{BACKEND_URL}/api/gst/forensics", json=data, timeout=120)
        return jsonify(response.json()), response.status_code
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000, host='0.0.0.0')
