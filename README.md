# 🛡️ BlockIntel — Blockchain-Powered Academic Credential Verification & AI Skill Intelligence

BlockIntel is an end-to-end decentralized credential verification and skill intelligence platform. It combines **Ethereum Sepolia Smart Contracts**, **FastAPI**, **MongoDB**, **Google Gemini AI**, and a modern **React + Vite** frontend to provide tamper-proof academic certificate verification, credential registration, on-chain revocation, and AI-driven skill extraction.

---

## 📑 Table of Contents

- [Features](#-features)
- [System Architecture](#-system-architecture)
- [Résumé Profile Flow](#-résumé-profile-flow)
- [Prerequisites](#-prerequisites)
- [Project Structure](#-project-structure)
- [Quick Start Guide](#-quick-start-guide)
  - [1. Database Setup (MongoDB)](#1-database-setup-mongodb)
  - [2. Backend Setup (FastAPI & Blockchain)](#2-backend-setup-fastapi--blockchain)
  - [3. Frontend Setup (React & Vite)](#3-frontend-setup-react--vite)
- [Environment Variables Reference](#-environment-variables-reference)
  - [Backend (.env)](#backend-env)
  - [Frontend (.env)](#frontend-env)
- [Provisioning the Administrator Account](#-provisioning-the-administrator-account)
- [Running the Services (Summary of Commands)](#-running-the-services-summary-of-commands)
- [Smart Contract Details (Hardhat)](#-smart-contract-details-hardhat)
- [Testing](#-testing)
- [Troubleshooting & FAQs](#-troubleshooting--faqs)

---

## 🚀 Features

- **🔒 Blockchain-Backed Credential Verification**: Real-time cryptographic verification of certificates on Ethereum Sepolia testnet using SHA-256 document hashing.
- **📜 Smart Contract Issuance & Revocation**: Authorized institutional issuers can register certificate fingerprints and revoke compromised or invalid credentials on-chain.
- **🤖 AI Skill & Competency Extraction**: Powered by Google Gemini to analyze certificate contents, detect domain skills, verify course objectives, and generate insights.
- **🧾 Résumé Profile & Linked Certificate Verification**: Upload a PDF résumé; the backend detects links in text and PDF annotations, downloads the linked certificates into a short-lived **in-memory** cache, verifies each SHA-256 fingerprint on Ethereum Sepolia, and stores résumé-person details, extracted skills, and verification results in the user profile.
- **📄 Native PDF Inspection & OCR Fallback**: High-speed digital text extraction with PyMuPDF, with automated Tesseract OCR fallback for scanned certificates.
- **🛡️ Secure Role-Based Access Control (RBAC)**: Secure authentication with JWT tokens, Argon2id password hashing, and role permissions (`admin`, `issuer`, `viewer`).
- **📊 Comprehensive Audit Trail & History**: Complete MongoDB audit logs for credential registrations, revocations, and system actions.

---

## 🏗️ System Architecture

```
┌────────────────────────────────────────────────────────┐
│             BlockIntel React UI (Vite)                │
│ (Overview | Verify | Register | Skills | Profile | Admin)│
└───────────────────────────┬────────────────────────────┘
                            │ HTTP / JSON (REST)
                            ▼
┌────────────────────────────────────────────────────────┐
│               BlockIntel FastAPI Backend               │
│                                                        │
│  ┌──────────────────┐  ┌────────────────────────────┐  │
│  │  PyMuPDF & OCR   │  │   Google Gemini AI Engine  │  │
│  └──────────────────┘  └────────────────────────────┘  │
│  ┌──────────────────┐  ┌────────────────────────────┐  │
│  │  JWT & Argon2id  │  │   Web3.py Blockchain Svc   │  │
│  └──────────────────┘  └────────────────────────────┘  │
└──────────────┬───────────────────────────┬─────────────┘
               │                           │
               ▼                           ▼
┌──────────────────────────────┐ ┌──────────────────────────────┐
│       MongoDB Database       │ │   Ethereum Sepolia Testnet   │
│  (Users, Audit, Credentials) │ │ (CredentialRegistry Contract)│
└──────────────────────────────┘ └──────────────────────────────┘
```

---

## 🧾 Résumé Profile Flow

The **Résumé Profile** tab lets any authenticated user upload their own PDF résumé; administrators may also target another account with `target_user_id`.

1. **Inspect** — PyMuPDF (plus OCR fallback) extracts text and structured person/degree/branch fields, while both plain-text URLs and clickable PDF URI annotations are collected.
2. **Extract skills** — Google Gemini produces skills/projects/summary; explicit skill keywords are also detected deterministically.
3. **Verify links** — Each linked PDF is fetched with SSRF protections (https-only, public IPs only, optional host allowlist, redirect validation, 10 MB cap), hashed with SHA-256, and checked with `BlockchainService.get_credential_status()`.
4. **Cache temporarily** — Raw certificate bytes and a first-page PNG preview live only in a server-side TTL/LRU memory cache (default 15 minutes). Nothing is written to disk or browser storage.
5. **Persist profile** — MongoDB collection `resume_profiles` stores the résumé hash, person details, skills, and per-certificate verification results. Raw PDF bytes are never stored there.

| Endpoint | Method | Auth | Purpose |
| :--- | :--- | :--- | :--- |
| `/api/profile/resume` | `POST` | User / Admin | Upload a résumé and create/update the profile. Admin may pass `?target_user_id=<id>`. |
| `/api/profile/me` | `GET` | User | Fetch the current user's saved profile. |
| `/api/profile/{user_id}` | `GET` | Admin | Fetch another user's saved profile. |
| `/api/profile/preview/{token}` | `GET` | Owner / Admin | Serve the short-lived first-page PNG preview of a linked certificate. |

---

## 📋 Prerequisites

Ensure you have the following installed on your machine:

| Requirement | Recommended Version | Purpose |
| :--- | :--- | :--- |
| **Node.js** | `>= 22.x` for Hardhat (frontend alone: `>= 18.x`) | Frontend development & smart contract tooling |
| **npm** | `>= 9.x` | Package manager for frontend |
| **Python** | `>= 3.10` | Backend REST API (`FastAPI`, `Web3.py`) |
| **Docker & Docker Compose** | Latest | Running MongoDB container effortlessly |
| **MongoDB** (Alternative) | `>= 7.0` | Local or cloud MongoDB instance (if not using Docker) |
| **Tesseract OCR** (Optional) | `>= 5.x` | Needed for OCR on scanned/image-based PDFs |

---

## 📁 Project Structure

```text
BlockIntel/
├── docker-compose.yml          # Container configuration for MongoDB
├── README.md                   # Complete setup and execution documentation
│
├── backend/                    # FastAPI backend service
│   ├── .env.example            # Backend environment template
│   ├── requirements.txt        # Python package dependencies
│   ├── pytest.ini              # Pytest configuration
│   ├── app/
│   │   ├── main.py             # FastAPI entrypoint, middleware, OCR & PDF endpoints
│   │   ├── blockchain_service.py # Web3.py wrapper for smart contract calls
│   │   ├── ai_skill_extractor.py # Google Gemini AI integration
│   │   ├── credential_extractor.py # Regex & semantic field extractor
│   │   ├── link_extractor.py    # Text + PDF annotation link detection
│   │   ├── link_verifier.py     # SSRF-safe fetch, SHA-256 & Sepolia status
│   │   ├── cache.py             # In-memory TTL/LRU certificate cache
│   │   ├── profile_models.py    # Pydantic schemas for saved résumé profiles
│   │   ├── profile_service.py   # Résumé → links → verification → profile flow
│   │   ├── auth/               # JWT authentication, security & router
│   │   ├── database/           # Motor async MongoDB client & repositories
│   │   └── routers/            # Blockchain, Credential & Profile endpoints
│   ├── blockchain/             # Hardhat Solidity smart contract project
│   │   ├── contracts/          # CredentialRegistry.sol
│   │   └── hardhat.config.ts   # Hardhat Sepolia configuration
│   ├── scripts/
│   │   └── create_admin.py     # Script to provision the initial administrator
│   └── tests/                  # Unit and integration tests (35 passing tests)
│
└── frontend/                   # React 18 + TypeScript + Vite frontend
    ├── .env.example            # Frontend environment template
    ├── package.json            # Node dependencies and scripts
    ├── vite.config.ts          # Vite bundler configuration
    ├── tailwind.config.js      # Tailwind CSS styling configuration
    └── src/
        ├── App.tsx             # Root React component and tab routing
        ├── components/         # Views: Verify, Register, Skills, Profile, History, Admin
        ├── context/            # AuthContext, ToastContext, SessionActivityContext
        └── services/           # Axios/Fetch API client
```

---

## ⚡ Quick Start Guide

Follow these steps sequentially to set up and start both the backend and frontend.

### 1. Database Setup (MongoDB)

BlockIntel uses MongoDB to store user profiles, credential metadata, and immutable audit logs.

#### Option A: Using Docker Compose (Recommended)

From the project root directory (`BlockIntel/`), run:

```bash
docker compose up -d
```

This launches a MongoDB 7.0 container on port `27017` with persistent data saved to the `mongodb_data` Docker volume.

To verify the container is running:
```bash
docker compose ps
```

#### Option B: Using Local MongoDB Service
If you already have MongoDB installed locally, ensure the service is running on port `27017`:
```bash
# Windows
net start MongoDB

# Linux
sudo systemctl start mongod

# macOS
brew services start mongodb-community
```

---

### 2. Backend Setup (FastAPI & Blockchain)

#### Step 2.1: Open a terminal and navigate to `backend`
```bash
cd backend
```

#### Step 2.2: Create and activate a Python Virtual Environment

- **On Windows (PowerShell):**
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  ```
  *(If you encounter an execution policy restriction in PowerShell, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first).*

- **On Windows (Command Prompt):**
  ```cmd
  python -m venv .venv
  .\.venv\Scripts\activate.bat
  ```

- **On macOS / Linux:**
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

#### Step 2.3: Install Python dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### Step 2.4: Configure Environment Variables
Copy the example environment file to `.env`:

- **Windows:**
  ```powershell
  copy .env.example .env
  ```
- **macOS / Linux:**
  ```bash
  cp .env.example .env
  ```

Open `.env` in your editor and fill in your values:

```ini
# AI Configuration (Get key from https://aistudio.google.com/)
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-3.8-flash

# Blockchain Configuration (Sepolia Testnet)
SEPOLIA_RPC_URL=https://eth-sepolia.g.alchemy.com/v2/your_alchemy_key
SEPOLIA_PRIVATE_KEY=your_signing_wallet_private_key_without_0x
CREDENTIAL_REGISTRY_ADDRESS=0xcf21df85c31abaaedb06678803fdf80361010cef

# MongoDB Database Configuration
MONGODB_URI=mongodb://localhost:27017
MONGODB_DATABASE=blockintel

# Authentication & JWT Configuration
JWT_SECRET_KEY=e834b6e2d19f50f24e9308643875323bb9a84976723e74a81692ecdbfca7b134
JWT_EXPIRE_MINUTES=60
JWT_ALGORITHM=HS256

# Allowed Frontend Origins (comma-separated)
FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Résumé Profile & linked certificate fetching
RESUME_MAX_LINKS=20
RESUME_CACHE_TTL_MINUTES=15
RESUME_CACHE_MAX_ENTRIES=100
LINK_MAX_BYTES=10485760
LINK_CONNECT_TIMEOUT=5
LINK_READ_TIMEOUT=15
LINK_FETCH_MODE=allowlist
LINK_ALLOWED_HOSTS=gateway.pinata.cloud,*.university.edu
PROFILE_RATE_LIMIT_REQUESTS=10
PROFILE_RATE_LIMIT_WINDOW=60
```

> 💡 **Tip for `JWT_SECRET_KEY`**: You can generate a cryptographically strong secret in your terminal using:
> ```bash
> python -c "import secrets; print(secrets.token_hex(32))"
> ```

#### Step 2.5: Compile the Smart Contract
The backend loads the contract ABI from Hardhat's generated artifacts. Those files are not included in the repository, so compile the contract once before starting the backend. The blockchain dependencies require Node.js 22 or newer.

```bash
cd blockchain
npm install
npx hardhat compile
cd ..
```

#### Step 2.6: Provision the Initial Administrator Account
Before starting the application, provision an initial administrator user:

```bash
python scripts/create_admin.py --name "System Administrator" --email admin@blockintel.org --password "AdminPassword123!"
```

*(You will use these credentials to log in on the frontend to access registration, revocation, and user management features).*

#### Step 2.7: Start the FastAPI Backend Server
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- **API Base URL**: `http://127.0.0.1:8000`
- **Interactive Swagger Docs**: `http://127.0.0.1:8000/docs`
- **Alternative ReDoc Docs**: `http://127.0.0.1:8000/redoc`
- **Health Check**: `http://127.0.0.1:8000/health`

---

### 3. Frontend Setup (React & Vite)

#### Step 3.1: Open a new terminal and navigate to `frontend`
```bash
cd frontend
```

#### Step 3.2: Install Node dependencies
```bash
npm install
```

#### Step 3.3: Configure Frontend Environment Variables
Copy the example environment file to `.env`:

- **Windows:**
  ```powershell
  copy .env.example .env
  ```
- **macOS / Linux:**
  ```bash
  cp .env.example .env
  ```

The `.env` file should contain:
```ini
VITE_API_BASE_URL=http://127.0.0.1:8000
```

#### Step 3.4: Start the Frontend Development Server
```bash
npm run dev
```

Open your browser and navigate to:
```
http://localhost:5173
```

---

## 🔑 Environment Variables Reference

### Backend (`backend/.env`)

| Variable | Required | Default / Example | Description |
| :--- | :---: | :--- | :--- |
| `GEMINI_API_KEY` | **Yes** | `AIzaSy...` | API Key from Google AI Studio for AI skill analysis |
| `GEMINI_MODEL` | No | `gemini-3.8-flash` | Gemini model variant to use for document analysis |
| `SEPOLIA_RPC_URL` | **Yes** | `https://eth-sepolia.g.alchemy.com/v2/...` | Ethereum Sepolia JSON-RPC endpoint |
| `SEPOLIA_PRIVATE_KEY`| **Yes** | `64_char_hex_without_0x` | Private key of the backend transaction signing account |
| `CREDENTIAL_REGISTRY_ADDRESS` | **Yes** | `0xcf21df85c31abaaedb06678803fdf80361010cef` | Deployed `CredentialRegistry` contract address |
| `SEPOLIA_LOGS_RPC_URL` | No | `https://ethereum-sepolia-rpc.publicnode.com` | RPC used only for `eth_getLogs` when rebuilding on-chain history |
| `SEPOLIA_DEPLOY_BLOCK` | No | auto-detected | Contract deployment block; set it to skip the startup binary search |
| `MONGODB_URI` | **Yes** | `mongodb://localhost:27017` | MongoDB connection connection URI |
| `MONGODB_DATABASE` | No | `blockintel` | MongoDB database name |
| `JWT_SECRET_KEY` | **Yes** | `random_32_byte_hex` | Symmetric secret key for signing JWT tokens |
| `JWT_EXPIRE_MINUTES` | No | `60` | JWT expiration lifetime in minutes |
| `JWT_ALGORITHM` | No | `HS256` | JWT signing algorithm |
| `FRONTEND_ORIGINS` | No | `http://localhost:5173,http://127.0.0.1:5173` | CORS allowed origins |
| `RESUME_MAX_LINKS` | No | `20` | Maximum certificate links extracted per résumé |
| `RESUME_CACHE_TTL_MINUTES` | No | `15` | Lifetime of in-memory certificate bytes and previews |
| `RESUME_CACHE_MAX_ENTRIES` | No | `100` | Maximum number of cached certificate entries (LRU eviction) |
| `LINK_MAX_BYTES` | No | `10485760` | Maximum downloadable linked certificate size (bytes) |
| `LINK_CONNECT_TIMEOUT` | No | `5` | Connection timeout for link fetching (seconds) |
| `LINK_READ_TIMEOUT` | No | `15` | Read timeout for link fetching (seconds) |
| `LINK_FETCH_MODE` | No | `allowlist` | `allowlist` (recommended) or `public`. Hosts are still restricted to public IPs. |
| `LINK_ALLOWED_HOSTS` | No | *(empty)* | Comma-separated allowed hosts for certificate links; supports `*.example.edu` wildcards. Required when `LINK_FETCH_MODE=allowlist`. |
| `PROFILE_RATE_LIMIT_REQUESTS` | No | `10` | Résumé uploads allowed per user within the rate-limit window |
| `PROFILE_RATE_LIMIT_WINDOW` | No | `60` | Rate-limit window in seconds |

> **Note:** With the default `LINK_FETCH_MODE=allowlist` and an empty `LINK_ALLOWED_HOSTS`, all certificate links are rejected. Add the hosts that may serve certificates (for example your IPFS gateway and institution domains) to `backend/.env`, or use `public` mode in a trusted development environment.

### Frontend (`frontend/.env`)

| Variable | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `VITE_API_BASE_URL` | **Yes** | `http://127.0.0.1:8000` | Target URL for the FastAPI backend server |

---

## 🧑‍💻 Provisioning the Administrator Account

The backend includes a dedicated CLI provisioning utility (`backend/scripts/create_admin.py`) using Argon2id password hashing:

```bash
# In backend/ directory with active venv:
python scripts/create_admin.py --name "Admin User" --email admin@blockintel.org --password "YourStrongPassword123!"
```

**Parameters:**
- `--name`: Display name of the administrator (Default: `System Administrator`)
- `--email`: Admin email address (Default: `admin@blockintel.org`)
- `--password`: Admin password (at least 8 characters). If omitted, the script prompts for it securely without echoing characters.

---

## 🏃 Running the Services (Summary of Commands)

Here is a quick cheat-sheet to launch everything across 3 terminals:

### Terminal 1: MongoDB Database
```bash
docker compose up -d
```

### Terminal 2: FastAPI Backend
```bash
cd backend
# Windows
.\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate

uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Terminal 3: React Frontend
```bash
cd frontend
npm run dev
```

---

## ⛓️ Smart Contract Details (Hardhat)

The Ethereum Sepolia smart contract code and deployment scripts are located in `backend/blockchain/`.

### Contract Summary
- **Contract Name**: `CredentialRegistry.sol`
- **Current Sepolia Deployment**: `0xcf21df85c31abaaedb06678803fdf80361010cef`
- **Compiler Version**: Solidity `0.8.34`

### Contract Capabilities
1. `registerCredential(bytes32 credentialHash)`: Authoritative registration of certificate hash by authorized issuers.
2. `revokeCredential(bytes32 credentialHash)`: Revocation of registered credentials by owner or authorized issuer.
3. `isCredentialValid(bytes32 credentialHash)`: Public read-only function returning whether a credential is valid (registered and not revoked).
4. `getCredentialStatus(bytes32 credentialHash)`: Returns `(bool registered, bool revoked, address issuer)`.
5. `addIssuer(address issuer)` & `removeIssuer(address issuer)`: Owner-managed access control for institutional issuers.

### Rebuilding History from Sepolia

MongoDB is only a local cache. To retrieve credential history directly from the blockchain, use:

```bash
curl "http://127.0.0.1:8000/api/blockchain/history?page=1&limit=10" | python -m json.tool
```

The endpoint scans `CredentialRegistered`, `CredentialRevoked`, `IssuerAuthorized` and `IssuerRemoved` events from the deployment block to the latest block, then refreshes each credential's live status with the contract getters. In the UI, open **History** and switch the source toggle from **MongoDB** to **Sepolia**.

On-chain records intentionally contain only hashes, issuer addresses, transaction hashes and timestamps — filenames and Pinata CIDs are not stored on-chain.

Some managed RPC plans reject `eth_getLogs`. The backend automatically falls back to a public Sepolia RPC; set `SEPOLIA_LOGS_RPC_URL` in `backend/.env` to use your own provider. Set `SEPOLIA_DEPLOY_BLOCK` to skip deployment-block detection.

### Running Hardhat Tests or Recompiling
```bash
cd backend/blockchain
npm install
npx hardhat test
```

---

## 🧪 Testing

### Backend Unit & Integration Tests (35 tests)
With your Python virtual environment activated in `backend/`:
```bash
pytest
```
*Tests cover JWT authentication, role permission boundaries, blockchain API mock endpoints, PDF extraction, MongoDB repositories, and the résumé profile flow (link extraction, mocked certificate fetch, Sepolia status, admin targeting, and preview authorization).*

### Frontend Typecheck & Build Validation
In `frontend/`:
```bash
# Run Oxlint linter
npm run lint

# Run TypeScript compile & Vite production build
npm run build
```

---

## ❓ Troubleshooting & FAQs

### 1. `ModuleNotFoundError: No module named 'fitz'`
- Ensure you activated your virtual environment before running `pip install -r requirements.txt`.
- Note: PyMuPDF installs as the `pymupdf` package, but is imported as `import fitz`.

### 2. `TesseractNotFoundError` or OCR fails on scanned PDFs
- Tesseract OCR is an external C++ binary required by `pytesseract`.
  - **Windows**: Download and install the [Tesseract installer for Windows](https://github.com/UB-Mannheim/tesseract/wiki), and add `C:\Program Files\Tesseract-OCR` to your system `PATH`.
  - **Ubuntu / Debian**: `sudo apt update && sudo apt install tesseract-ocr`
  - **macOS**: `brew install tesseract`

### 3. Backend shows "MongoDB initialization deferred" or database is degraded
- Verify Docker is running and execute `docker compose up -d`.
- Test if port 27017 is listening: `curl http://localhost:27017` or check `docker compose ps`.

### 4. "Not authorized issuer" error when registering credentials
- The Ethereum private key configured in `SEPOLIA_PRIVATE_KEY` corresponds to an Ethereum wallet address. That address must either be the contract `owner` or must have been authorized by calling `addIssuer(address)` on the `CredentialRegistry` contract.
- Verify wallet authorization using `python check_blockchain.py` inside the `backend/` directory.

### 5. CORS Errors when accessing the API from the frontend
- Ensure your backend `.env` contains:
  ```ini
  FRONTEND_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
  ```
- Ensure both frontend and backend are running on their default ports (`5173` and `8000`).

### 6. `Contract artifact not found`
- From the `backend/` directory, run `cd blockchain && npm install && npx hardhat compile`.
- This generates the ABI artifact the backend needs under `backend/blockchain/artifacts/`.
- If `npm install` warns that a dependency requires Node.js `>=22`, switch to Node.js 22 or newer before running Hardhat.
