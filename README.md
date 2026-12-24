# Brain MRI Review Assistant (Mars Shot X, AI Track)

**Research prototype. Not a medical device. The radiologist always makes the final decision.**

## Run it (Windows PowerShell, Python 3.10–3.12, Node 18+)
Step 1, train in Google Colab (T4 GPU): upload `notebooks/train_mri_model.py`, run `!python train_mri_model.py`.
Put `mri_model.pth` in `backend\model\` and `split.json` in `eval\`.

Step 2, from the project folder:
```powershell
python -m venv venv
.\venv\Scripts\python -m pip install -r backend\requirements.txt
copy backend\.env.example backend\.env    # API key optional; without it a template summary is used
git clone https://github.com/Sanvitha174/Mars-Shot-X-Dataset-.git data
.\venv\Scripts\python eval\evaluate_flags.py
.\venv\Scripts\python eval\llm_as_judge.py            # needs API key
.\venv\Scripts\python eval\llm_as_judge.py --compare  # after adding your own scores
cd backend; ..\venv\Scripts\python -m uvicorn main:app --port 8000
```
Step 3, second terminal: `cd frontend; npm install; npm run dev`, then open http://localhost:5173.

## Project description
**Problem.** Reviewing many MRI slices takes time, and attention varies.

**Solution and AI use.** A ResNet18 classifier (4 classes) computes `abnormal_prob = 1 - P(notumor)`. Scores >= 0.70 are priority, 0.40–0.69 uncertain, below 0.40 likely normal. Grad-CAM shows where the model looked. An LLM drafts a note from structured JSON only.

**Novelty.** Three-tier triage, a summary model that never sees the image, an automatic output check with template fallback, a review audit trail and failure cases shown inside the product.

**User advantages.** Suspicious slices are easy to find; drafts are editable; uncertainty is explicit.

**Evaluation.** 70/15/15 stratified split with identical-looking images grouped before splitting. Binary metrics at 0.40 (anything sent to review) and 0.70, plus 4-class metrics. Summaries are scored 1–5 on accurate, complete, no invented findings, clear and cautious, then audited by hand.

**Results** (fill in from your run of `eval/metrics.json`):

| Test slices | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|
| | | | | | |

Judge means, human agreement and rubric changes: record here after your audit.

**Risks and limits.** No patient IDs, so slices from one patient may sit in both train and test and inflate results. Classes may differ in plane, contrast or source, which the model can exploit. Scores are uncalibrated. Grad-CAM is coarse and can mislead. Only three tumour patterns; no stroke or bleeding. Not clinically validated.

**Safeguards.** Persistent warnings, no definitive wording, output check, human approve/edit/escalate, hackathon data only. The output check is a keyword and slice-number filter and cannot catch every error.

**Roadmap.** Patient-level and external validation, probability calibration, DICOM series support, anomaly detection for unfamiliar inputs.

**GitHub.** _add link_

## Commit history
```powershell
git init
git add .gitignore README.md notebooks; git commit -m "Add training pipeline"
git add backend; git commit -m "Add inference API, Grad-CAM and guarded summary"
git add frontend; git commit -m "Add review dashboard"
git add eval DEMO_SCRIPT.md; git commit -m "Add evaluation and demo script"
```
Keep committing as you train, test and refine.
