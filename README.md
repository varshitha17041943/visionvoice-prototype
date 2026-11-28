# VisionVoice — Voice-First Accessible Assistant for India

VisionVoice is a hands-free, voice-first prototype built for blind and visually impaired smartphone users across India. It replaces multi-step visual menus and vulnerable on-screen PIN pads with a continuous multilingual voice loop, spoken readbacks, and dual voice + biometric face authentication.

---

## Key Features

* **Fraud-Safe Voice + Face-Verified UPI Payments:** Users initiate payments by voice (e.g., *"Pay 150 rupees to Ravi"*). VisionVoice reads back the recipient and amount, requires spoken amount confirmation (*"Confirm 150"*), and verifies live front-camera face alignment before completing the transaction—automatically aborting on amount mismatches or unverified faces.
* **Off-Screen Notification Reader & Voice Reply:** Reads unread messages and alerts sequentially (*"Repeat all my notifications"*) and supports hands-free spoken replies (*"Reply reaching soon"*).
* **Turn-by-Turn Spoken GPS Navigation:** Provides distance and landmark-based walking guidance (*"Navigate to Secunderabad Station"*).
* **One-Command Emergency SOS:** Triggers an audible alert, captures live GPS coordinates, and dispatches alerts to emergency contacts (*"Emergency SOS"*).
* **Multilingual Indian Language Support:** Supports English (`en-IN`), Hindi (`hi-IN`), Telugu (`te-IN`), Tamil (`ta-IN`), Kannada (`kn-IN`), Malayalam (`ml-IN`), Marathi (`mr-IN`), Bengali (`bn-IN`), Gujarati (`gu-IN`), Punjabi (`pa-IN`), Urdu (`ur-IN`), and 12 additional Indian languages—with instant voice switching and localized command prompts.
* **Zero API Keys Required:** Runs out-of-the-box using FastAPI, SQLite, browser-native Web Speech API (STT/TTS), and MediaDevices Webcam API.

---

## Project Structure

```text
visionvoice-prototype/
├── main.py                # FastAPI backend, multilingual NLU parser, SQLite store, and voice UI
├── requirements.txt       # Python dependencies
├── Dockerfile             # Container image definition
├── docker-compose.yml     # Single-command startup on port 3000
├── .env.example           # Environment variable template (runs without .env)
├── .gitignore             # Ignored local cache and database files
└── README.md              # Project documentation
```

---

## Quick Start (Docker)

```bash
docker-compose up --build
```

Open **`http://localhost:3000`** in Google Chrome or Microsoft Edge, allow Microphone and Camera permissions, and tap anywhere on the screen once to start.

---

## Local Development (Without Docker)

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 3000
```

Open **`http://localhost:3000`** in Chrome or Edge.

---

## Sample Voice Commands

* **Switch Language:** *"Telugu"*, *"Hindi"*, *"Tamil"*, *"Kannada"*, *"English"*
* **UPI Payment:** *"Pay 150 rupees to Ravi"* → *"Confirm 150"* (or *"Cancel"*)
* **Notifications:** *"Repeat all my notifications"* → *"Next notification"* / *"Reply On my way"*
* **Navigation:** *"Navigate to Secunderabad Station"* → *"Next step"*
* **Emergency:** *"Emergency SOS"*
* **Audio Controls:** *"Speak slower"* / *"Speak faster"* / *"Help"*
