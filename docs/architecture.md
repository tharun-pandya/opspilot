# Architecture

```mermaid
flowchart LR
    Image[Work order image] --> OCR[OCR and preprocessing]
    OCR --> Parse[Rule based field extraction]
    Parse --> Validate[Validation and review]
    Validate --> Predict[Machine time predictor]
    Predict --> Schedule[CP-SAT scheduler]
    Validate --> Baselines[FIFO and EDD baselines]
    Baselines --> Schedule
    Schedule --> Check[Independent checker]
    Check --> Metrics[Metrics and replay]
    Metrics --> Explain[Explanation]
    Explain --> API[FastAPI]
    API --> UI[React frontend]
```

## Folders

- `src/opspilot/config.py` holds the machine park, routes and thresholds.
- `core` holds the dataclasses and the minute clock.
- `data_gen` creates orders, history and document images with ground truth.
- `ocr` prepares images and reads words with Tesseract.
- `extraction` turns words into fields and decides which orders need review.
- `prediction` predicts standard minutes from family, operation and quantity.
- `scheduling` builds jobs, solves plans, checks them and measures them.
- `explain` explains late jobs and searches the local knowledge documents.
- `api` stores orders and runs and exposes the HTTP endpoints.
- `evaluation` runs seeded experiments and writes the report.
- The React frontend lives in `frontend/`.
- `knowledge` holds the fictional factory notes used by `/ask`.
- `tests` holds the pytest suites; `scripts` holds small demo commands.

The planner clock starts at 08:00 on the plan start date. One working day is 480 minutes and every day is treated as a working day.
