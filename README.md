# Brain MRI Review Assistant – AI-Assisted Triage Workstation

![Python](https://img.shields.io/badge/Python-3.12-blue)
![React.js](https://img.shields.io/badge/React.js-Frontend-61DAFB)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![ONNX Runtime](https://img.shields.io/badge/ONNX_Runtime-Inference-005CED)
![PyTorch](https://img.shields.io/badge/PyTorch-Training-EE4C2C)
![License](https://img.shields.io/badge/License-MIT-yellow)

An AI-powered healthcare web application that analyzes greyscale **Brain MRI slices** using **Deep Learning (ResNet18)** and **Grad-CAM**, helping prioritize abnormal scans for radiologist review.

---

## Live Demo

https://brain-mri-review-assistant-seven.vercel.app/

## GitHub Repository

https://github.com/Veeramallesh94/Brain-MRI-Review-Assistant

---

## Project Overview

Brain MRI Review Assistant is a full-stack AI triage prototype that processes greyscale brain MRI slices and flags potential abnormalities across tumour patterns. The platform provides a clean interface for uploading slices, viewing abnormal probability scores, toggling **Grad-CAM attention heatmaps**, reading structured draft summaries, and recording human review actions.

> **Disclaimer:** Research prototype only — not a medical device and not intended for clinical diagnosis. Human radiologist review is required for all slices.

---

## Key Features

- Upload single or multiple greyscale Brain MRI slices
- AI-powered abnormality scoring and priority triage (`Priority`, `Uncertain`, `Normal`)
- 4-class Brain MRI classification (`glioma`, `meningioma`, `notumor`, `pituitary`)
- Interactive **Grad-CAM heatmap** toggle with adjustable opacity slider
- Structured AI draft summary with suggested next steps and precautions
- Human-in-the-loop review actions (`Approve`, `Edit Summary`, `Flag for Senior Review`)
- Model evaluation bar displaying unseen test metrics
- Lightweight **ONNX Runtime** backend optimized for Render Free Tier (512 MB RAM)

---

## Tech Stack

### Frontend
- React.js
- Vite
- Tailwind CSS

### Backend
- FastAPI
- Python
- Uvicorn
- ONNX Runtime
- NumPy
- Pillow

### AI & Computer Vision
- PyTorch (model training & ONNX export)
- ResNet18
- ONNX (`mri_model.onnx`)
- Lightweight Grad-CAM (`fc_weights.npy` + NumPy)

---

## Project Structure

```text
brain-mri-assistant/
├── backend/
│   ├── model/
│   │   ├── fc_weights.npy
│   │   ├── gradcam.py
│   │   ├── mri_model.onnx
│   │   └── mri_model.pth
│   ├── services/
│   ├── .env.example
│   ├── export_onnx.py
│   ├── main.py
│   └── requirements.txt
├── data/
├── eval/
├── frontend/
│   ├── src/
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── notebooks/
├── DEMO_SCRIPT.md
└── README.md