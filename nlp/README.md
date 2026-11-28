# HYGIA — Food-Safety NLP Module (Baseline Implementation)

HYGIA is a food-safety intelligence and surveillance platform focused initially on restaurants across Hyderabad, India.

This repository houses the **NLP and Text Intelligence Module**, maintained by **Person 3** (NLP Engineer). It provides automated categorization of food-safety inspection findings and citizen complaints into canonical safety categories.

---

## 1. Project Purpose & Critical Disclosures

The HYGIA NLP module ingests unstructured natural language text—such as regulatory inspection observations and consumer citizen complaints—and classifies them into standardized canonical food-safety violation categories.

> [!IMPORTANT]
> **Regulatory Training vs. Citizen Complaints Disclosure**:
> - This baseline model was trained and cross-validated on a small corpus of **73 atomic regulatory inspection finding records** written by trained enforcement officers (GHMC, TG-SAFE, Food Safety Task Force).
> - It has **NOT** yet been trained or independently validated on consumer-generated citizen complaints (e.g. social media posts, review platform commentary, informal citizen submissions).
> - **Predictions are linguistic probability assessments only and DO NOT constitute evidence verification**: All model predictions must explicitly retain `verification_status: "Under Review"` and must never be treated as confirmed factual violations without independent physical inspection or authoritative documentation.

---

## 2. System Architecture

```text
HYGIA-NLP/
├── .venv/                      # Python 3.11.9 virtual environment (excluded from Git)
├── api/
│   ├── complaints.py           # POST /ml/classify FastAPI endpoint with Pydantic schemas
│   └── main.py                 # FastAPI application entrypoint & health checks
├── data/
│   ├── raw/
│   │   └── HYGIA_Person1_Final.xlsx  # Raw master database workbook from Person 1
│   ├── annotations/
│   │   └── README.md           # Annotation schema, guidelines, and leakage prevention rules
│   └── processed/
│       ├── inspection_findings.csv   # 73 clean atomic finding records for baseline training
│       └── annotation_review.csv     # 24 records routed to human review (ambiguous/unmapped)
├── models/
│   └── complaint_classifier.pkl      # Trained Pipeline (TfidfVectorizer + LogisticRegression)
├── reports/
│   ├── data_audit.md           # Phase 1 dataset audit report
│   ├── dataset_analysis.md     # Phase 2 exploratory data analysis report
│   ├── model_evaluation.md     # 5-fold StratifiedGroupKFold out-of-fold evaluation report
│   ├── category_distribution.png    # Category balance visualization
│   ├── verification_distribution.png # Evidence status visualization
│   └── confusion_matrix.png         # Out-of-fold confusion matrix heatmap
├── src/
│   ├── analyze_dataset.py      # Exploratory dataset analysis & figure generation script
│   ├── data_audit.py           # Phase 1 data audit script
│   ├── predict.py              # Prediction engine with uncertainty abstention
│   ├── prepare_dataset.py      # Finding extraction & clause segmentation script
│   ├── text_utils.py           # Text normalization and plural stemming
│   └── train.py                # Pipeline training & StratifiedGroupKFold cross-validation
├── tests/
│   ├── test_api.py             # FastAPI endpoint and schema tests
│   ├── test_dataset.py         # Dataset integrity and non-replication tests
│   └── test_predict.py         # Model loading, prediction, and abstention tests
├── .gitignore                  # Standard Git ignore rules
├── requirements.txt            # Project dependencies
└── README.md                   # Complete module documentation
```

---

## 3. Installation & Environment Setup

The module runs on **Python 3.11.9** in an isolated `.venv` environment. To avoid execution policy restrictions on Windows PowerShell, run all scripts directly via `.venv\Scripts\python.exe`.

### Dependencies (`requirements.txt`)
- `pandas` (>=2.2.0)
- `numpy` (>=1.26.0)
- `openpyxl` (>=3.1.2)
- `scikit-learn==1.9.1` (pinned exact tested training version)
- `matplotlib` (>=3.8.0)
- `seaborn` (>=0.13.0)
- `joblib` (>=1.3.0)
- `fastapi` (>=0.110.0)
- `uvicorn` (>=0.28.0)
- `pydantic` (>=2.6.0)

### Setup Commands
```powershell
# Create virtual environment if not present
python -m venv .venv

# Install required dependencies
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

---

## 4. Workflow & CLI Execution

### Step 1: Run Data Audit
Audit the raw Excel workbook schema, sheets, foreign keys, and missingness:
```powershell
.venv\Scripts\python.exe src\data_audit.py
```
*Outputs: `reports/data_audit.md`*

### Step 2: Prepare the Dataset
Extract atomic single-violation finding clauses from composite inspection narratives, avoiding cross-category narrative replication:
```powershell
.venv\Scripts\python.exe src\prepare_dataset.py
```
*Outputs:*
- `data/processed/inspection_findings.csv` (73 clean finding records across 32 inspection groups)
- `data/processed/annotation_review.csv` (24 ambiguous, non-violation, or multi-issue unsegmented records)

### Step 3: Run Exploratory Dataset Analysis
Analyze class distribution, group sizes, and verification breakdown, generating figures:
```powershell
.venv\Scripts\python.exe src\analyze_dataset.py
```
*Outputs:*
- `reports/dataset_analysis.md`
- `reports/category_distribution.png`
- `reports/verification_distribution.png`

### Step 4: Train and Evaluate Baseline Model
Train the TF-IDF + Logistic Regression pipeline using 5-Fold StratifiedGroupKFold on duplicate-aware text clusters:
```powershell
.venv\Scripts\python.exe src\train.py
```
*Outputs:*
- `models/complaint_classifier.pkl` (Serialized model pipeline artifact)
- `reports/model_evaluation.md` (Detailed metrics and per-class reports)
- `reports/confusion_matrix.png` (Confusion matrix figure)

### Step 5: Run Unit Tests
Run the automated test suite covering dataset integrity, duplicate-aware grouping, prediction, abstention, and API schemas:
```powershell
.venv\Scripts\python.exe -m unittest discover tests
```

---

## 5. Model Architecture & Evaluation Results

### Pipeline Specification
1. **Preprocessor**: Text normalization and plural stemming (`src.text_utils.normalize_food_safety_text`).
2. **Vectorizer**: `TfidfVectorizer(ngram_range=(1, 2), min_df=1, sublinear_tf=True)`.
3. **Classifier**: `LogisticRegression(class_weight="balanced", C=3.0, max_iter=1000, random_state=42)`.

### Validation Strategy: 5-Fold StratifiedGroupKFold (Duplicate-Aware Grouping)
- **Grouping Protocol**: Identical finding texts across different inspections are clustered into 29 meta-groups, ensuring zero text-level overlap between train and validation sets in any fold.
- **Dataset**: 73 samples across 32 inspections (29 duplicate-aware clusters).

### Out-of-Fold Cross-Validation Metrics

| Canonical Category | Precision | Recall | F1-Score | Support |
|---|---|---|---|---|
| **Expired food** | 1.000 | 1.000 | **1.000** | 10 |
| **Improper storage** | 0.957 | 1.000 | **0.978** | 22 |
| **Kitchen hygiene** | 0.895 | 0.944 | **0.919** | 18 |
| **Pest infestation** | 1.000 | 0.923 | **0.960** | 13 |
| **Staff hygiene** | 1.000 | 0.900 | **0.947** | 10 |
| **Overall Macro Avg** | **0.9703** | **0.9535** | **0.9608** | **73** |
| **Overall Weighted Avg** | **0.9609** | **0.9589** | **0.9590** | **73** |

---

## 6. Prediction Engine Usage

Import and call `predict_complaint` directly from Python:

```python
from src.predict import predict_complaint

result = predict_complaint("Cockroaches were seen near food preparation.")
print(result)
# Output:
# {
#   "predicted_category": "Pest infestation",
#   "model_confidence": 0.4383,
#   "prediction_status": "Predicted"
# }
```

### Safety & Abstention Mechanics
- **Uncertainty Threshold**: Configured centrally at `DEFAULT_UNCERTAINTY_THRESHOLD = 0.35`. If the top predicted class probability is below this threshold, the engine abstains:
  ```python
  # Output when confidence < 0.35:
  # {
  #   "predicted_category": None,
  #   "model_confidence": 0.28,
  #   "prediction_status": "Uncertain - Abstained (Below threshold 0.35)"
  # }
  ```
- **Empty Input Validation**: Blank or whitespace inputs return `Rejected: Empty Input` with 0.0 confidence.
- **Evidence Verification Policy**: Model confidence is strictly a linguistic score. **Model output is never marked as 'Verified'**.

---

## 7. FastAPI Service

### Start the Local API Server
```powershell
.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```
Interactive API documentation is accessible at `http://127.0.0.1:8000/docs`.

### Endpoint: `POST /ml/classify`

**Request:**
```http
POST /ml/classify HTTP/1.1
Host: 127.0.0.1:8000
Content-Type: application/json

{
  "complaint_text": "Cockroaches were seen near food preparation."
}
```

**Response (`200 OK`):**
```json
{
  "success": true,
  "predicted_category": "Pest infestation",
  "model_confidence": 0.4383,
  "prediction_status": "Predicted",
  "verification_status": "Under Review"
}
```

*Note: `verification_status` is guaranteed to return `"Under Review"`. NLP predictions cannot alter evidence verification.*

---

## 8. Integration Instructions for Main HYGIA Backend

The NLP module is designed to integrate into the main platform architecture managed by Person 2 (Backend / Platform Engineer) and Person 1 (Database / Data Engineer):

### 1. Ingestion Endpoint
- Person 2's backend service routes incoming citizen complaints to:
  `POST http://<nlp-host>:8000/ml/classify`
- Payload: `{"complaint_text": "<text>"}`
- The endpoint is stateless and thread-safe, making it suitable for direct container deployment (Docker/FastAPI).

### 2. Database Schema Alignment (Supabase)
When persisting classified complaints into the shared Supabase backend, Person 2 should map the response as follows:
- `complaint_text` &rarr; `complaints.complaint_text` (TEXT)
- `predicted_category` &rarr; `complaints.predicted_category` (VARCHAR, nullable)
- `model_confidence` &rarr; `complaints.model_confidence` (FLOAT)
- `prediction_status` &rarr; `complaints.prediction_status` (VARCHAR)
- `verification_status` &rarr; `complaints.verification_status` (VARCHAR, defaults to `'Under Review'`)

### 3. Asynchronous Task Worker Integration
For high-volume citizen review ingestion:
- Backend enqueues raw complaint strings into a Redis / Celery or Supabase edge queue.
- Worker calls `/ml/classify` in batch or async HTTP.
- Results update the `complaints` table with categories and confidence flags.
- Low-confidence records (`predicted_category: null`, `prediction_status: 'Uncertain - Abstained'`) are routed directly to the human moderator triage queue.

### 4. Human Verification Loop
- **Critical Policy**: No complaint is marked as `"Verified"` via NLP.
- Verification status transitions from `"Under Review"` to `"Verified"` or `"Dismissed"` only when a verified official inspection report, FSSAI notice, or photographic proof is verified by the platform moderation team.

---

## 9. Known Limitations

1. **Small Inspection Corpus**:
   - The current baseline is trained on **73 clean finding records** extracted from 32 inspections.
   - While cross-validation demonstrates high macro-F1 (0.9608) on standard regulatory terminology, sample sizes per category range between 10 and 22 records.
2. **Regulatory vs. Citizen Complaint Modality**:
   - The dataset contains enforcement inspection narratives written by food safety officers.
   - It has **NOT** been evaluated on noisy, colloquial citizen complaints (e.g., social media slang, informal reviews).
3. **Unrepresented Categories**:
   - The taxonomy defines 8 canonical categories, but only **5 categories** are currently represented in available data: `Improper storage`, `Kitchen hygiene`, `Pest infestation`, `Expired food`, `Staff hygiene`.
   - `Food contamination`, `Water contamination`, and `Food adulteration` currently have zero training records and are excluded from model outputs until real verified instances are annotated.
