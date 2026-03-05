# 📄 Agent 1: Document Ingestion - Testing Guide

## 🎯 What Documents to Upload

Agent 1 can process these document types:

### 1. **Financial Statements** (PDF)
- Balance Sheet
- Profit & Loss Statement
- Cash Flow Statement
- Annual Reports

**What it extracts:**
- Revenue, EBITDA, Net Profit
- Total Debt, Net Worth
- Current Assets/Liabilities
- Financial Ratios (50+ ratios)
- Accounting Standard (Ind AS vs IGAAP)
- Auditor Qualifications

### 2. **GST Returns** (PDF/CSV/XLSX)
- GSTR-1 (Outward Supplies)
- GSTR-3B (Summary Return)
- GSTR-2A (Purchase Register)
- GSTR-9 (Annual Return)

**What it extracts:**
- Turnover figures
- Tax amounts
- Cross-verification flags
- Fraud detection (circular trading, tax evasion)

### 3. **Bank Statements** (PDF/CSV/XLSX)
- Any Indian bank format (20+ banks supported)
- 3-6 months recommended

**What it extracts:**
- Total Receipts/Payments
- Average Balance
- Cheque Returns
- EMI Bounces
- Salary Credits
- Cash Withdrawals

### 4. **Legal Documents** (PDF)
- MCA Filings
- Sanction Letters
- Loan Agreements
- Court Documents

**What it extracts:**
- Covenants (DSCR requirements, etc.)
- Charge Registry
- Legal Cases

### 5. **CIBIL Reports** (PDF)
- Commercial Credit Report (CMR)

**What it extracts:**
- CMR Score
- Overdue Amounts
- Suit Filed Cases
- DPD (Days Past Due)

---

## 🆓 Where to Find FREE Test Documents

### **Option 1: Use Sample Indian Company Data**

#### **Listed Companies (Free Annual Reports)**
1. **BSE/NSE Websites**
   - Go to: https://www.bseindia.com/
   - Search any company (e.g., "Tata Motors")
   - Download Annual Report (PDF)
   - Contains: Balance Sheet, P&L, Cash Flow

2. **Company Websites**
   - Example: https://www.tatamotors.com/investors/
   - Look for "Investor Relations" → "Annual Reports"

#### **Recommended Test Companies:**
- **Tata Motors** - Large cap, detailed financials
- **Infosys** - IT sector, clean books
- **Reliance Industries** - Conglomerate
- **HDFC Bank** - Banking sector

### **Option 2: Government/Public Databases**

#### **MCA Portal (Ministry of Corporate Affairs)**
- Website: https://www.mca.gov.in/
- Search company by CIN/Name
- Download: Annual Returns, Financial Statements
- **Note:** Requires registration (free)

#### **RBI Database**
- Website: https://www.rbi.org.in/
- Financial data for banks and NBFCs

### **Option 3: Create Sample Documents**

I'll create sample test documents for you:

---

## 📝 Sample Test Documents

### **Sample 1: Financial Statement (Copy to PDF)**

```
ABC INDUSTRIES PVT LTD
BALANCE SHEET AS AT 31ST MARCH 2024

ASSETS
Current Assets
  Cash and Cash Equivalents         ₹ 15,00,00,000
  Trade Receivables                 ₹ 45,00,00,000
  Inventory                         ₹ 30,00,00,000
  Total Current Assets              ₹ 90,00,00,000

Non-Current Assets
  Property, Plant & Equipment       ₹ 80,00,00,000
  Total Non-Current Assets          ₹ 80,00,00,000

TOTAL ASSETS                        ₹ 170,00,00,000

LIABILITIES
Current Liabilities
  Trade Payables                    ₹ 35,00,00,000
  Short-term Borrowings             ₹ 25,00,00,000
  Total Current Liabilities         ₹ 60,00,00,000

Non-Current Liabilities
  Long-term Borrowings              ₹ 45,00,00,000
  Total Non-Current Liabilities     ₹ 45,00,00,000

EQUITY
  Share Capital                     ₹ 20,00,00,000
  Reserves & Surplus                ₹ 45,00,00,000
  Total Equity                      ₹ 65,00,00,000

TOTAL LIABILITIES & EQUITY          ₹ 170,00,00,000

PROFIT & LOSS STATEMENT
Revenue from Operations             ₹ 120,00,00,000
Cost of Goods Sold                  ₹ 72,00,00,000
Gross Profit                        ₹ 48,00,00,000
Operating Expenses                  ₹ 30,00,00,000
EBITDA                              ₹ 18,00,00,000
Depreciation                        ₹ 5,00,00,000
EBIT                                ₹ 13,00,00,000
Interest Expense                    ₹ 6,00,00,000
Profit Before Tax                   ₹ 7,00,00,000
Tax Expense                         ₹ 2,00,00,000
Net Profit                          ₹ 5,00,00,000

RATIOS
Current Ratio: 1.5
Debt-Equity Ratio: 1.08
DSCR: 1.31
Interest Coverage: 2.17

Accounting Standard: Ind AS
Auditor: M/s ABC & Associates
Auditor Opinion: Unqualified
```

### **Sample 2: GST Return (Copy to CSV)**

```csv
Period,GSTR-1 Turnover,GSTR-3B Turnover,GSTR-2A Purchases,Tax Paid
Apr-2023,9500000,9400000,5700000,1692000
May-2023,9800000,9700000,5850000,1746000
Jun-2023,10200000,10100000,6080000,1818000
Jul-2023,9900000,9800000,5940000,1764000
Aug-2023,10100000,10000000,6060000,1800000
Sep-2023,10300000,10200000,6180000,1836000
Oct-2023,10500000,10400000,6300000,1872000
Nov-2023,10700000,10600000,6420000,1908000
Dec-2023,11000000,10900000,6540000,1962000
Jan-2024,10800000,10700000,6480000,1926000
Feb-2024,11200000,11100000,6720000,1998000
Mar-2024,11500000,11400000,6900000,2052000
```

### **Sample 3: Bank Statement (Copy to CSV)**

```csv
Date,Description,Debit,Credit,Balance
01-Apr-2023,Opening Balance,,,5000000
05-Apr-2023,Customer Payment - INV001,,2500000,7500000
08-Apr-2023,Salary Payment,1200000,,6300000
12-Apr-2023,Supplier Payment - CHQ123,1800000,,4500000
15-Apr-2023,Customer Payment - INV002,,3200000,7700000
18-Apr-2023,EMI - HDFC Bank,450000,,7250000
22-Apr-2023,Customer Payment - INV003,,2800000,10050000
25-Apr-2023,Supplier Payment - CHQ124,2100000,,7950000
28-Apr-2023,Cash Withdrawal,500000,,7450000
30-Apr-2023,Closing Balance,,,7450000
```

### **Sample 4: CIBIL Report (Copy to text)**

```
CIBIL COMMERCIAL CREDIT REPORT

Company Name: ABC Industries Pvt Ltd
PAN: AABCA1234B
CIN: U17110MH2010PTC123456

CMR Score: 6 (Scale 1-10, 10 being best)

Credit Facilities:
Total Sanctioned Amount: ₹70,00,00,000
Total Outstanding: ₹45,00,00,000

Overdue Amount: ₹0
Suit Filed Cases: 0
Written Off Amount: ₹0

Days Past Due (DPD):
Current: 0 days
Maximum DPD (Last 12 months): 15 days
Maximum DPD (Last 24 months): 30 days

Credit History:
- No defaults in last 12 months
- Regular repayment pattern
- 2 active term loans
- 1 working capital facility
```

---

## 🧪 How to Test

### **Step 1: Create Test Files**

1. Copy the sample data above
2. Save as:
   - `financial_statement.pdf` (use Word → Save as PDF)
   - `gst_returns.csv`
   - `bank_statement.csv`
   - `cibil_report.pdf`

### **Step 2: Upload to Agent 1**

1. Go to: http://localhost:5000/document-ingestion
2. Drag & drop all files
3. Enter Company Name: "ABC Industries Pvt Ltd"
4. Enter GSTIN: "27AABCA1234B1Z5"
5. Click "Run Agent 1 Ingestion Pipeline"

### **Step 3: Expected Results**

You should see:
- ✅ **Parsed Documents**: 4 files with OCR quality scores
- ✅ **GST Forensics**: Clean (no flags) or minor mismatches
- ✅ **Bank Analytics**: Health score ~75-85
- ✅ **Financial Intelligence**: 30-40 ratios computed
- ✅ **CIBIL Snapshot**: CMR Score 6, No overdues
- ✅ **Legal Intelligence**: No charges/cases

---

## 🎯 Advanced Testing Scenarios

### **Scenario 1: Fraud Detection Test**

Modify GST CSV to trigger flags:
```csv
# Make GSTR-2A > GSTR-3B (Circular Trading)
Apr-2023,9500000,9400000,14000000,1692000
```

**Expected:** `CIRCULAR_TRADING_RISK` flag

### **Scenario 2: Cash Economy Test**

Modify Bank Statement to show low receipts:
```csv
# Total receipts much lower than GST turnover
Total Receipts: ₹60,00,00,000 (vs GST: ₹120,00,00,000)
```

**Expected:** `CASH_ECONOMY_INDICATOR` flag

### **Scenario 3: Poor CIBIL Test**

Modify CIBIL Report:
```
CMR Score: 3
Overdue Amount: ₹5,00,00,000
Suit Filed Cases: 2
Max DPD: 90 days
```

**Expected:** High-risk CIBIL snapshot

---

## 📚 Additional Resources

### **Free Document Sources:**

1. **Kaggle Datasets**
   - https://www.kaggle.com/datasets
   - Search: "financial statements", "bank statements"

2. **GitHub Repositories**
   - Search: "sample financial statements India"
   - Many repos have test data

3. **Academic Resources**
   - University case studies
   - Business school materials

4. **Government Open Data**
   - https://data.gov.in/
   - Financial datasets

---

## ⚠️ Important Notes

1. **Privacy**: Never upload real company documents without permission
2. **Testing**: Use only sample/public data for testing
3. **OCR Quality**: PDF quality affects extraction accuracy
4. **File Size**: Max 50MB per file
5. **Formats**: PDF (best), CSV, XLSX supported

---

## 🚀 Quick Test Command

```bash
# Create sample files quickly
cd "c:\Hackthons\Vivriti Capital IIT Hyderabad\intelli-credit"
mkdir test_documents

# Copy sample data from above into:
# test_documents/financial_statement.pdf
# test_documents/gst_returns.csv
# test_documents/bank_statement.csv
# test_documents/cibil_report.pdf
```

---

**Ready to test!** Upload these documents and see Agent 1 in action! 🎉
