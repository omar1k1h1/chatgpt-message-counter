# ChatGPT Message Counter

Counts how many messages **you** sent vs. how many the **assistant** (and its **tools**) sent in your ChatGPT data export.  
No sign-in required. Runs on your computer only.

---

## What you need
- **Python 3.8+** installed  
  - Windows: open PowerShell and run `python --version`
  - macOS/Linux: open Terminal and run `python3 --version`

> If you don’t have Python:  
> - Windows/macOS: https://www.python.org/downloads/

---

## Get your ChatGPT export (ZIP)
1. Open ChatGPT in a web browser.
2. Go to **Settings → Data controls → Export data**.
3. You’ll get an email with a **download link**. Save the ZIP to your **Downloads** folder.  
   (You can also unzip it, but the ZIP works fine.)

---

## Download this script
Save `chatgpt_message_counter.py` into a folder (for example, your Documents or the repo folder).

---

## Run it (the easy copy-paste way)

### Windows (PowerShell)
1. Open the folder where you saved the script.  
   Shift + Right-click → **Open PowerShell window here**.
2. Run one of these:

**ZIP directly:**
```powershell
python .\chatgpt_message_counter.py "$env:USERPROFILE\Downloads\Chatgpt-Exported-Data--8-28-2025.zip"

or if you unzipped the folder
python .\chatgpt_message_counter.py "$env:USERPROFILE\Downloads\Chatgpt-Exported-Data--8-28-2025"

a CSV
python .\chatgpt_message_counter.py "$env:USERPROFILE\Downloads\Chatgpt-Exported-Data--8-28-2025.zip" --csv ".\messages_by_month.csv"

macOS / Linux (Terminal)
python3 ./chatgpt_message_counter.py "$HOME/Downloads/Chatgpt-Exported-Data--8-28-2025.zip"
# or the extracted folder:
python3 ./chatgpt_message_counter.py "$HOME/Downloads/Chatgpt-Exported-Data--8-28-2025"

Tip: Keep the path in quotes. It prevents issues if your path has spaces.

What You will see:

====== ChatGPT Message Counts ======
Your messages (role=user):      1234
Assistant messages:             1400
Tool messages:                  120
Total messages:                 2754

Per-month breakdown (YYYY-MM):
  2025-07: total=...  (you=..., assistant=..., tool=...)
  2025-08: total=...  (you=..., assistant=..., tool=...)