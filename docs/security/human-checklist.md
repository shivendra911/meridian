# Human Security & Identity Checklist

**Audience**: Human Repository Owner (`shivendra911`)  
**Context**: Phase 0 — Security and Quarantine Audit for Meridian Life Layer  
**Objective**: Enumerate administrative security actions that can only be performed by the account owner in GitHub or cloud provider dashboards.

---

## 1. Secrets & Token Rotation

Even though git scans confirm no active `.env` files are tracked in git history, please verify and execute the following:

- [ ] **Database Connection Strings**: If any database credentials (e.g. Neon PostgreSQL, MongoDB Atlas) were ever shared or tested in unsecured environments, rotate the passwords and update your local `.env` files.
- [ ] **AI API Keys**: If Google Gemini or other LLM API keys were previously stored in past local environments, rotate them in the Google AI Studio console.
- [ ] **Service Role Keys**: Generate a fresh, high-entropy secret for `MARKET_SERVICE_KEY` when establishing the inter-service communication between Life API and the Market Service.

---

## 2. GitHub Account & Access Reviews

Review access privileges on GitHub account `shivendra911`:

- [ ] **Two-Factor Authentication (2FA)**:
  - Navigate to GitHub **Settings > Password and authentication**.
  - Confirm 2FA is active and using an authenticator app (TOTP) or hardware security key.
- [ ] **Personal Access Tokens (PATs)**:
  - Navigate to GitHub **Settings > Developer settings > Personal access tokens**.
  - Review all Active Fine-grained and Classic tokens. Revoke any expired, unneeded, or overly permissive tokens (especially those with `repo` write access that are no longer in active use).
- [ ] **Authorized OAuth Apps**:
  - Review **Settings > Applications > Authorized OAuth Apps**.
  - Revoke any third-party tools, IDE extensions, or services that no longer require repository access.
- [ ] **Deploy Keys & Webhooks**:
  - In `shivendra911/Job_Data_Orchestration` **Settings > Deploy keys**, verify that only your trusted CI/CD deployment keys exist.
  - In `shivendra911/meridian` **Settings > Deploy keys**, confirm only authorized keys exist.
  - In **Settings > Webhooks**, check if any unexpected webhook endpoints or third-party CI services (e.g., legacy test runners) are receiving push events.

---

## 3. Deployments & Cloud Infrastructure

- [ ] **Render / Cloud Deploy Hook**:
  - Inspect your Render dashboard for `job-ingestion-api.onrender.com`.
  - Confirm whether automatic deploys on push to `main` are enabled.
  - Ensure production environment variables on Render are encrypted and up to date.
- [ ] **MongoDB Server (Placeflow Database)**:
  - If a dedicated read-only role is ever provisioned for Life layer fallback access (Decision D2b), ensure it has only `read` privileges on specific collections (`college_placement_db`) and cannot perform any administrative or write actions.

---

## 4. Assessment Trace Removal Confirmation

- [ ] **Permission to Remove `assessment.pdf`**:
  - `assessment.pdf` (137 KB) is currently tracked at the root of `Job_Data_Orchestration`.
  - Please provide written approval to remove this file from git tracking so that the repository represents a clean open-source product.
