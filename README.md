# RoadWatch

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![PyTorch](https://img.shields.io/badge/PyTorch-YOLO-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Kaggle](https://img.shields.io/badge/Trained_on-Kaggle_Notebooks-20BEFF?logo=kaggle&logoColor=white)](https://www.kaggle.com/code)

An AI-powered road damage reporting and administration portal built with
**Python**, **Streamlit**, **SQLite**, and **Ultralytics YOLO**.

Citizens can upload or capture road images, run automated damage detection,
submit reports with location and condition details, and track ticket status.
Administrators can review all reports, inspect AI-annotated images, analyze
damage trends, and update ticket progress.

## Table of Contents

- [Features](#features)
  - [Citizen Portal](#citizen-portal)
  - [Admin Portal](#admin-portal)
  - [AI Damage Detection](#ai-damage-detection)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation](#installation)
  - [Prerequisites](#prerequisites)
  - [Clone the Repository](#1-clone-the-repository)
  - [Create and Activate a Virtual Environment](#2-create-and-activate-a-virtual-environment)
  - [Install Dependencies](#3-install-dependencies)
  - [Run the Application](#4-run-the-application)
- [Default Administrator](#default-administrator)
- [Application Workflow](#application-workflow)
- [Data Storage](#data-storage)
- [Command-Line Prediction](#command-line-prediction)
- [Privacy and Security](#privacy-and-security)
- [Future Enhancements](#future-enhancements)
- [Author](#author)

## Features

### Citizen Portal

- Register and sign in with a username or email address
- Upload a road image or capture one using the device camera
- Detect road damage with a trained YOLO object-detection model
- View AI bounding boxes and a damage summary
- Report potholes and the following crack types:
  - Pothole
  - Alligator crack
  - Transverse crack
  - Longitudinal crack
- Receive automatic priority assessments
- Add road location, optional notes, and road conditions
- Submit official reports and receive a unique ticket ID
- View submission history and track progress

### Admin Portal

- View all citizen reports in a searchable queue
- Filter reports by status, ticket ID, location, or username
- Download report data as CSV
- Review an AI-annotated damage image for each ticket
- Update report status:
  - AI Verified
  - Assigned to Dept
  - Fixed
- View summary counts for total, pending, assigned, and resolved reports
- Analyze detected damage types and priority distributions
- Open the submitted location in Google Maps

### AI Damage Detection

- The YOLO model was trained in a Kaggle Notebook; the trained checkpoint is
  `models/roadwatch_corrected_best.pt`
- The application loads this checkpoint for local inference and does not train
  the model when it runs
- Runs inference at a default confidence threshold of `0.15`
- Produces an annotated image and detection counts
- Saves prediction results under `predictions/<run-name>/`
- Determines priority from detected hazards:
  - **High Priority**: pothole or alligator crack
  - **Moderate Priority**: transverse crack
  - **Low Priority**: longitudinal crack
  - **No Hazards Detected**: no supported damage detected

## Technology Stack

| Technology | Purpose |
| --- | --- |
| Python | Core application logic |
| Streamlit | Citizen and administrator web interfaces |
| Ultralytics YOLO | Road damage object detection |
| PyTorch | YOLO model runtime |
| SQLite | User authentication and report storage |
| Bcrypt | Password hashing |
| Pillow | Image loading and preprocessing |
| Pandas | Report tables and CSV export |

## Project Structure

```text
RoadWatch/
├── app/
│   ├── login_page.py
│   ├── citizen_dashboard.py
│   ├── admin_dashboard.py
│   ├── auth.py
│   ├── database_creator.py
│   └── predict.py
├── requirements.txt
├── models/
│   └── roadwatch_corrected_best.pt
└── README.md
```

The following runtime items are created automatically when needed and should
not be uploaded with the source code:

```text
RoadWatch/
├── roadwatch_users_copy.db  # Created by database_creator.py on first startup
├── temp_uploads/            # Created when a citizen uploads an image
└── predictions/             # Created after the first YOLO prediction
```

If a local database or runtime folder already exists, it is updated during use
instead of recreated. Add these runtime items to `.gitignore` to keep personal
uploads, prediction output, and application data out of version control.

## Installation

### Prerequisites

- Python 3.10 or newer
- NVIDIA GPU optional; the current application is configured for CPU inference
- Pip

### 1. Clone the Repository

```powershell
git clone https://github.com/Bhautik32/RoadWatch.git
cd RoadWatch
```

### 2. Create and Activate a Virtual Environment

Windows:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

Command Prompt:

```bat
venv\Scripts\activate.bat
```

Linux or macOS:

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Run the Application

```powershell
streamlit run app/login_page.py
```

Open the local URL shown in the terminal, usually
`http://localhost:8501`.

The application initializes the SQLite database and creates the required
`user` and `reports` tables automatically.

## Default Administrator

The database initialization script creates a default administrator when no
matching account exists.

| Role | Username | Password |
| --- | --- | --- |
| Administrator | `admin` | `AdminPass123` |

> **Security note:** Change or remove these default credentials before
> deploying or sharing the application. The password is stored as a Bcrypt
> hash, but `database_creator.py` contains the development credential and
> should not be used unchanged in production.

## Application Workflow

```text
Citizen
  |
  v
Register / Login
  |
  v
Upload or Capture Road Image
  |
  v
YOLO Image Inference
  |
  v
Damage Counts and Priority Assessment
  |
  v
Enter Location and Road Conditions
  |
  v
Save Report to SQLite
  |
  v
Admin Review and Status Updates
```

## Data Storage

| Item | Location | Purpose |
| --- | --- | --- |
| User accounts | `roadwatch_users_copy.db` | Authentication and roles; created automatically on first startup |
| Citizen reports | `roadwatch_users_copy.db` | Ticket and report details; created automatically when the reports table is initialized |
| YOLO model | `models/roadwatch_corrected_best.pt` | Damage detection |
| Uploaded images | `temp_uploads/` | Temporary citizen image storage; folder created automatically |
| AI predictions | `predictions/` | Annotated prediction images; folder created automatically after prediction |

The database contains two main tables:

- `user`: account ID, username, email, password hash, and role
- `reports`: ticket ID, citizen, timestamp, location, damage assessment,
  priority, conditions, status, notes, and annotated image path

## Command-Line Prediction

The YOLO detector can also run without the Streamlit interface:

```powershell
python predict.py "path\to\road-image.jpg"
```

Use a custom confidence threshold:

```powershell
python predict.py "path\to\road-image.jpg" --conf 0.25
```

For a folder:

```powershell
python predict.py "path\to\image-folder"
```

## Privacy and Security

- Passwords are hashed with Bcrypt instead of stored as plain text
- Citizen reports are retrieved by the logged-in username
- Do not commit real citizen addresses or sensitive report data
- Remove or replace the included SQLite database before public deployment
- Replace the default administrator credentials before deployment
- Verify the YOLO model and uploaded content before production use
- The application is an academic and municipal-support prototype, not an
  official road-inspection or emergency-response system

## Future Enhancements

- Replace hard-coded database paths with project-relative paths
- Add geolocation and real latitude/longitude capture
- Integrate a municipality or department assignment system
- Improve citizen report ownership and authorization
- Add audit history for ticket status changes
- Improve YOLO class performance and evaluation metrics
- Add automated tests for authentication and report workflows
- Add deployment configuration and environment variables
- Add notifications for report status updates
- Add an interactive map of report locations

## Author

**Sarvaiya Bhautik**

BCA - Artificial Intelligence and Data Analytics

- GitHub: [Bhautik32](https://github.com/Bhautik32)
- LinkedIn: [Sarvaiya Bhautik](https://www.linkedin.com/in/sarvaiya-bhautik)
