# FlytBase Drone Security Analyst Agent — Technical Report

## 1. Project Overview & Problem Statement
- **Context**: Autonomous security monitoring for fixed properties using docked drones.
- **Challenge**: Processing continuous video feeds and telemetry streams, detecting security violations, generating contextual alerts, and providing historical audit trails without heavy compute infrastructure or local model dependencies.
- **Solution**: A lightweight, Python-based prototype "Drone Security Analyst Agent" featuring simulated telemetry and video frames, rule-based object analysis, SQLite persistence, historical search, and an interactive Streamlit dashboard.

---

## 2. Implemented Features & Capabilities
- **Simulated Drone Input**: Sequential telemetry (position x, y, altitude, ISO timestamp) and text-based video frames modeling docked and patrolling flight scenarios.
- **Object Extraction**: Rule-based parsing of frame descriptions to extract detected objects (`person`, `vehicle`) with confidence scores and robust negative phrase filtering (*"no person"*).
- **Security Rule Evaluation**: Configurable Python rules identifying 3 distinct security scenarios with correct severity ratings (Medium and High).
- **Alert Generation & Deduplication**: Storage of security events and alerts with guaranteed idempotency on re-processing.
- **Historical Frame Search**: Flexible SQLite-backed search filtering by object type and time range, returning deduplicated frames with telemetry and detections.
- **Interactive Dashboard**: Streamlit web app providing drone status, alerts feed, processed frames index, search filters, and safe data refresh.

---

## 3. System Architecture & Component Interactions
- **Architecture Style**: Modular monolithic prototype (no microservices, Kafka, or Kubernetes).
- **Pipeline Flow**: 
  - `Simulator` → `SQLite Storage` → `Frame Processor` → `Alert Engine` → `Search Engine` → `Streamlit Dashboard`.
- **Component Breakdown**:
  - `src/config.py`: Centralized configuration and path management.
  - `src/storage.py`: SQLite connection handling, schema creation, and reusable CRUD functions.
  - `src/simulator.py`: Telemetry and text-based frame generator.
  - `src/frame_processor.py`: Text description parser extracting objects and preventing duplicates.
  - `src/security_rules.py`: Rule evaluation logic for entrance gates, restricted areas, and perimeter activity.
  - `src/alert_engine.py`: Orchestrates rule evaluation and event/alert persistence with deduplication.
  - `src/search.py`: Query builder for object and time-range filtering.
  - `src/app.py`: Streamlit dashboard UI.

---

## 4. Technology Stack & Rationale
- **Python (3.11+)**: Core programming language.
- **Streamlit**: Selected for the dashboard; enables rapid UI development and seamless free-tier deployment (Streamlit Cloud / Render).
- **SQLite (`sqlite3`)**: Zero-configuration, file-based relational database; perfect for lightweight frame indexing and persistence without requiring external database servers.
- **Pytest**: Native testing framework ensuring robust unit and integration verification.
- **Design Decisions**: Zero external AI APIs or local vector DBs required; fully self-contained, offline-capable, and reproducible.

---

## 5. Database Structure & Relationships
The relational database consists of 4 core tables:
1. **`frames`**: `frame_id` (PK), `frame_number`, `timestamp`, `description`, `telemetry_json`.
2. **`detected_objects`**: `object_id` (PK), `frame_id` (FK → `frames`), `object_type`, `confidence`, `description`.
3. **`events`**: `event_id` (PK), `timestamp`, `description`, `severity`, `status`.
4. **`alerts`**: `alert_id` (PK), `event_id` (FK → `events`, nullable), `timestamp`, `alert_type`, `message`, `resolved`.

---

## 6. Drone Telemetry Simulation & Frame Processing
- **Simulation**: Generates realistic flight data (docked state at 0.0m altitude; patrol states at 15.0m altitude with 2D coordinates).
- **Processing**: Reads frames sequentially, parses text descriptions to identify objects while filtering out negated mentions (e.g., `"no person detected"`), and records structured objects into SQLite.
---

## 7. Object Extraction & Security Alert Rules
- **Object Extraction**: Scans frame descriptions for keywords (`person`, `vehicle`) while ignoring negated phrases.
- **Security Rules**:
  1. *Person near entrance gate* (`entrance` or `gate`) → **Medium severity** (`unauthorized_person_entrance`).
  2. *Vehicle near restricted area* (`restricted` or `loading area`) → **High severity** (`restricted_area_vehicle`).
  3. *Person standing next to vehicle near perimeter* (`perimeter` + both person and vehicle present) → **High severity** (`person_near_vehicle_perimeter`).

---

## 8. Frame Indexing & Historical Search
- SQLite queries with `SELECT DISTINCT`, chronological ISO timestamp sorting, and optional object type and time-range filters. Each matching frame is returned with its parsed telemetry and all associated detected objects.

---

## 9. Streamlit Dashboard Functionality
Organized into 4 interactive views:
1. **Overview & Status**: Summary metrics (total frames, object counts, active alerts) and latest drone telemetry.
2. **Security Alerts Feed**: Color-coded severity badges (🔴 High, 🟠 Medium), alert messages, and event context.
3. **Processed Frames & Detections**: Expandable frame-by-frame index with text descriptions and detected objects.
4. **Historical Search**: Interactive search interface powered by `search_frames()`, featuring filters for object type and time range.

---

## 10. Testing Strategy & Actual Test Results
- **Test Coverage**: 23 comprehensive unit and integration tests covering storage, simulation, processing, security rules, and search.
- **Result**: `23 passed in 0.89s` (100% passing).

---

## 11. Setup & Execution Instructions
1. **Create Virtual Environment**:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
2. **Install Dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
3. **Run Test Suite**:
   ```powershell
   pytest -v
   ```
4. **Launch Dashboard**:
   ```powershell
   streamlit run src/app.py
   ```

---

## 12. Current Limitations & Future Improvements
- **Current Limitations**: 
  - Video frames and drone telemetry are simulated (using text descriptions rather than raw RTSP/H.264 video streams).
  - Object extraction uses keyword/rule-based text processing rather than deep computer vision.
- **Future Improvements**: 
  - Integrate a hosted multimodal vision API (e.g., GPT-4o / Claude Vision via OpenRouter) for real image understanding.
  - Connect live drone telemetry protocols (MAVLink / FlytBase SDK).

