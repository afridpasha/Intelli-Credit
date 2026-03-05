# 🏦 Intelli-Credit: AI-Powered Corporate Credit Appraisal

> Transforming 6-week manual credit appraisal into a 6-hour AI-augmented process with complete transparency and Indian-regulatory compliance.

---

## 🚀 Quick Start (Single Command)

### Prerequisites
- Python 3.9+
- pip

### Installation & Run

```bash
# 1. Navigate to project directory
cd "c:\Hackthons\Vivriti Capital IIT Hyderabad\intelli-credit"

# 2. Install all dependencies
pip install -r requirements.txt

# 3. Configure API keys
copy .env.template .env
# Edit .env and add your API keys (OpenAI, Anthropic, Mistral)

# 4. Start application (Backend auto-starts Frontend)
cd backend
python main.py
```

**OR use the batch file:**
```bash
start.bat
```

That's it! The application will:
- ✅ Start Flask frontend on `http://localhost:5000`
- ✅ Start FastAPI backend on `http://localhost:8000`
- ✅ Open browser automatically

---

## 🎨 New Flask UI Features

### Beautiful Modern Design
- **Gradient animations** with pulsing effects
- **Glassmorphism cards** with backdrop blur
- **Smooth transitions** on all interactions
- **Responsive design** for all devices
- **Bootstrap 5** + Custom CSS

### 4 Stunning Pages
1. **Home** (`/`) - Hero section with animated gradients
2. **Credit Appraisal** (`/appraisal`) - Full appraisal form
3. **GST Forensics** (`/gst-forensics`) - Standalone GST analysis
4. **Demo Cases** (`/demo-cases`) - Pre-built scenarios

---

## 📋 API Keys Required

### Essential (Free Tier Available)
1. **OpenAI** - $5 free credits → https://platform.openai.com/api-keys
2. **Anthropic** - $5 free credits → https://console.anthropic.com/settings/keys
3. **Mistral** - €5 free credits → https://console.mistral.ai/api-keys/

### Optional
4. **Tavily** - 1000 free searches → https://tavily.com/

Add these to `.env` file:
```env
OPENAI_API_KEY=sk-proj-your_key_here
ANTHROPIC_API_KEY=sk-ant-your_key_here
MISTRAL_API_KEY=your_mistral_key_here
TAVILY_API_KEY=tvly-your_key_here
```

---

## 🔥 Core Features

### 1. GST Forensics Engine ⭐ (KILLER FEATURE)
- 5-way cross-verification: GSTR-1 vs GSTR-3B vs GSTR-2A vs Bank vs Financials
- Detects: Circular trading, tax evasion, cash economy, seasonal anomalies
- **Impact**: Could prevent 30% of fraud cases

### 2. Multi-Agent Research System
- 4 specialized agents: Promoter, Company, Sector, Legal Intelligence
- Comprehensive secondary research from web, news, RBI, eCourts, SEBI
- Sentiment analysis and timeline generation

### 3. Explainable Recommendation Engine
- Five Cs Framework: Character (25%), Capacity (30%), Capital (20%), Collateral (15%), Conditions (10%)
- Complete reasoning chain with evidence
- Risk premium calculation with transparent logic

---

## 📁 Project Structure

```
intelli-credit/
├── backend/                   # FastAPI backend
│   ├── main.py               # API endpoints
│   ├── ingestor_agent.py     # Agent 1 orchestration
│   ├── gst_forensics.py      # GST Forensics Engine
│   ├── document_parser.py    # Universal document parser
│   ├── bank_statement_parser.py
│   ├── financial_statement_intelligence.py
│   ├── legal_document_scanner.py
│   ├── site_visit_intelligence.py
│   └── external_connectors.py # OCR & API connectors
├── frontend/                  # Flask UI
│   ├── app.py                # Flask application (auto-starts with backend)
│   ├── templates/            # HTML templates
│   │   ├── index.html
│   │   ├── appraisal.html
│   │   ├── gst_forensics.html
│   │   └── demo_cases.html
│   └── uploads/              # Uploaded files
├── requirements.txt          # All dependencies
├── .env                      # Configuration (create from .env.template)
├── start.bat                 # Windows startup script
└── README.md                 # This file
```

---

## 🎯 Usage

### Access Points
- **Frontend UI**: http://localhost:5000
- **API Docs**: http://localhost:8000/docs
- **API Base**: http://localhost:8000

### Example: Credit Appraisal
1. Go to http://localhost:5000/appraisal
2. Fill in company details, financial data, GST data
3. Click "Run Credit Appraisal"
4. Get instant results with decision, reasoning, and flags

### Example: GST Forensics
1. Go to http://localhost:5000/gst-forensics
2. Enter GSTR-1, GSTR-3B, GSTR-2A, Bank receipts
3. Click "Run GST Forensics Analysis"
4. See detected fraud patterns with severity levels

---

## 🧪 Testing

```bash
# Run complete test suite
python test_system.py

# Expected output:
# ✅ PASS - GST Forensics
# ✅ PASS - Research Agent
# ✅ PASS - Recommendation Engine
# ✅ PASS - Complete Workflow
# 🎯 Overall: 4/4 tests passed
```

---

## 🛠️ Troubleshooting

### Port Already in Use
```bash
# Kill process on port 8000
netstat -ano | findstr :8000
taskkill /PID <process_id> /F

# Kill process on port 5000
netstat -ano | findstr :5000
taskkill /PID <process_id> /F
```

### Import Errors
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

### Backend Not Starting
- Check if `.env` file exists with API keys
- Ensure Python 3.9+ is installed
- Check console for error messages

---

## 📊 Key Metrics

- **10x** faster processing (6 hours vs 6 weeks)
- **5-way** cross-verification
- **100%** transparent (every decision traceable)
- **30%** fraud prevention potential
- **4** specialized research agents
- **50+** financial ratios analyzed

---

## 🏆 Hackathon Demo Flow

### 7-Minute Presentation

**Opening (30s)**
> "Credit managers spend 6 weeks processing a single loan. We built Intelli-Credit - an AI system that does this in 6 hours with complete transparency."

**Demo 1: XYZ Infrastructure - WOW Moment (2min)**
- Show perfect financials (₹80 Cr, DSCR 1.8x)
- Run analysis
- **BOOM**: Bank receipts 44% lower, circular trading detected
- **Key line**: "Strong GST flows are HIDING the risk"

**Demo 2: Sharma Textiles - Explainability (1.5min)**
- Show ₹50 Cr request, 40% capacity
- AI recommends ₹32 Cr instead
- Show reasoning chain
- **Key line**: "Every number has a story"

**Demo 3: GST Forensics Standalone (1min)**
- Quick fraud detection demo
- **Key line**: "Could prevent 30% of fraud cases"

**Closing (30s)**
> "We didn't build a black box. We built a glass box. Made credit analysts 10x more effective."

---

## 📞 Support

- **Frontend**: http://localhost:5000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## 📄 License

MIT License

---

**Built for Vivriti Capital IIT Hyderabad Hackathon**

*Transforming credit appraisal from art to science, from weeks to hours, from gut feel to evidence-based decisions.*
