# Deploy TrueScholar LIVE on Hugging Face Spaces (Free 16 GB RAM CPU)

This gives judges a **real, public, interactive URL** where they can type ANY question, upload PDFs, sign in as Student/Faculty/Admin, and watch live **FAISS + BM25 + DeBERTa-v3 NLI** inference run in the cloud — **zero paid APIs**!

> **Keep all 3 links for Dec 21st:**
> - **Offline Stage Demo:** `http://localhost:5173/` (`scripts/start_all.ps1`)
> - **Public Interactive Showcase (GitHub Pages):** https://snehaanand21.github.io/HackWithAmpyo-TrueScholar/
> - **Public Live Cloud App (Hugging Face Space):** `https://<your-hf-username>-truescholar.hf.space`

---

## Step-by-Step (Takes ~5 Minutes)

1. **Create a free Hugging Face account:** https://huggingface.co/join
2. **Create a new Space:** https://huggingface.co/new-space
   - **Space name:** `truescholar`
   - **License:** `mit`
   - **SDK:** **`Docker`** → pick **`Blank`**
   - **Hardware:** **`CPU basic · 2 vCPU · 16 GB · FREE`**
   - **Visibility:** **`Public`**
   - Click **Create Space**.
3. **Upload the Space config (either in browser or via Git):**
   - Open your repo folder in PowerShell and run:
     ```powershell
     cd C:\Users\user\Downloads\HackWithAmpyo
     git remote add hf https://huggingface.co/spaces/<YOUR_HF_USERNAME>/truescholar
     ```
   - On Hugging Face Space **Files → + Add file → Create a new file**, edit **`README.md`** and ensure the top header says:
     ```yaml
     ---
     title: TrueScholar
     emoji: 🛡️
     colorFrom: green
     colorTo: teal
     sdk: docker
     app_port: 7860
     pinned: false
     ---
     ```
   - Copy **`Dockerfile.hf`** to **`Dockerfile`** on the Space (or rename before pushing to the `hf` branch only):
     ```powershell
     git checkout -b hf-deploy
     Copy-Item Dockerfile.hf Dockerfile -Force
     git add Dockerfile
     git commit -m "chore(hf): use unified single-container Dockerfile on port 7860"
     git push hf hf-deploy:main --force
     git checkout main
     ```
   *(When prompted for password, paste a Hugging Face **Write** Access Token from https://huggingface.co/settings/tokens.)*
4. **Wait ~4–6 minutes for the Docker build.**  
   Once the badge turns **`Running`**, open:
   **`https://<YOUR_HF_USERNAME>-truescholar.hf.space`**

Everything — **Student AI Chat (FAISS + BM25 + PS2 live)**, **PS2 Verify Lab**, **Faculty PDF Upload & Audit**, **Admin Console**, **Evaluation Metrics**, and **Health** — will be **100% live & public**!

### Demo Accounts (on your Space)
- **Student:** `student@truescholar.edu` / `student123`
- **Faculty:** `faculty@truescholar.edu` / `faculty123`
- **Admin:** `admin@truescholar.edu` / `admin123`
