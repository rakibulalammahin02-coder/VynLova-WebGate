# VynLova WebGate

A modular command-line web auditing, source extraction, endpoint scanning, and website maintenance utility built in Python.

- **Developed by:** VynLova
- **Developer:** Rakibul Alam Mahin
- **Entry Point:** `vlsg.py`
- **Prompt:** `VLWG>>>`

---

## Termux Setup Guide (Fresh Install)

Follow these steps in order on a newly installed Termux app:

### 1. Update Termux & Install Required System Packages
    pkg update && pkg upgrade -y
    pkg install python git -y

### 2. Clone the Repository
    git clone https://github.com/rakibulalammahin02-coder/VynLova-WebGate.git
    cd VynLova-WebGate

### 3. Install Python Dependencies
    pip install requests charset-normalizer google-genai

### 4. Set Up Your Gemini API Key (Optional for AI Features)
Get your own API key from Google AI Studio and save it permanently in Termux:

    echo 'export GEMINI_API_KEY="YOUR_GEMINI_API_KEY"' >> ~/.bashrc
    source ~/.bashrc

(Replace `YOUR_GEMINI_API_KEY` with your actual key. Non-AI commands work without an API key.)

### 5. Launch VynLova WebGate
    python3 vlwg.py

---

## Updating Later
To pull the latest updates from GitHub anytime:

    cd ~/VynLova-WebGate
    git pull

---

## Disclaimer
This tool is built strictly for educational purposes, personal web development, and authorized website maintenance.