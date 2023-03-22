# Privacy‑Aware Knowledge Vault — User Stories & Acceptance Criteria

**Projekt:** Privacy‑Aware Knowledge Vault
**Scope:** MVP (Document upload, ABAC enforcement, Search, Auth)

---

## Releases / Epics

**Release 0 — MVP**

* Epic A: Document Upload & Storage
* Epic B: ABAC Enforcement (JWT + DB attributes)
* Epic C: Search (metadata + full‑text, ABAC filtered)
* Epic D: Authentication & Gateway (Cognito + API Gateway)
* Epic E: Audit & Logging (immutable events, CloudTrail integration)

**Release 1 — Enrichment & Extraction**

* Epic F: Extraction pipeline (OCR/Textract + text extraction)
* Epic G: Metadata Auto‑Tagging (LLM or classifier)
* Epic H: Quarantine / Malware scanning

**Release 2 — RAG Chat & Governance**

* Epic I: RAG + Chat interface (LLM + Retrieval) with ABAC on chunks
* Epic J: PII Detection & Redaction
* Epic K: OPA Policy Engine integration (optional)

---

## Epic A – Document Upload & Storage (detailed stories)

### US A.1 — Upload document (authenticated user)

**As a** authenticated user
**I want** to upload a file (PDF, image, text)
**So that** it is stored in the vault and metadata is recorded

**Acceptance Criteria (AC)**

1. Endpoint: `POST /api/v1/documents` accepts multipart/form‑data: `file`, optional `title`, optional `tags`.
2. Returns `201 Created` with JSON `{ documentId, status }` on success.
3. File is stored in S3 at `s3://<bucket>/inbox/<documentId>/<filename>` with server‑side encryption (SSE‑KMS).
4. DB `documents` row created with fields: `document_id, owner_id, uploaded_at, status='uploaded', allowed_roles[], department, checksum, s3_path`.
5. Upload enforces max size (configurable default: 50MB). Over‑limit ⇒ `413 Payload Too Large`.
6. Request requires a valid JWT (Cognito); missing/invalid ⇒ `401`.
7. Upload is idempotent: if client provides `checksum` and a record with same checksum exists, return existing `documentId` and `200 OK`.
8. On S3 write failure, API returns `502 Bad Gateway` and schedules background retry (retry logged).

**Edge & Negative Cases**

* Unsupported content type ⇒ `415 Unsupported Media Type`.
* Network interruption mid‑upload ⇒ client can resume (client uses retries and checksum validation).
* Suspicious file (malware) detected by async scanner ⇒ document status set to `quarantined` and user receives notification.

---

### US A.2 — List my documents (paginated)

**As a** user
**I want** to list documents I can access
**So that** I can see metadata without content

**AC**

1. Endpoint: `GET /api/v1/documents?owned=true|all&page=<n>&size=<s>` supports pagination (cursor or limit/offset). Default page size 50, max 500.
2. Only documents within ABAC scope for the caller are returned (server enforces filtering using JWT claims + DB attributes).
3. Each item includes `documentId, title, status, allowedRoles, department, uploadedAt`.
4. If user has no accessible docs, return `200 OK` with empty `items`.
5. Performance: 95p latency < 300ms for metadata retrieval under 100 RPS test.

**Edge Cases**

* Requesting page beyond last ⇒ empty list.
* SQL timeout ⇒ 503 with retry headers.

---

## Epic B – ABAC Enforcement (detailed)

### US B.1 — Enforce ABAC on every request

**As a** system
**I must** ensure a user only sees documents allowed by ABAC rules

**AC**

1. JWT validated by API Gateway (Cognito). Claims consumed: `sub` (userId), `cognito:groups` or custom `roles`, `department`, optional `clearance`.
2. Server computes access: allow if `intersection(user.roles, document.allowed_roles) != ∅ AND user.department == document.department` (policy parameterizable).
3. Deny by default if attributes missing (fail‑closed).
4. Denied requests return `403 Forbidden` with logged audit event (`actorId, actorRoles, documentId, timestamp, reason`).
5. All allow/deny decisions MUST be logged to immutable audit store (CloudWatch Logs + optional append‑only S3 archive).
6. Admins can change ABAC rules via a secure admin API; changes apply to subsequent requests.

**Security Edge**

* Token tampering (unsigned tokens) must be rejected because signature verified by API Gateway.
* Race conditions: if document attributes change during request, system should re‑validate before returning content.

---

## Epic C – Search (detailed)

### US C.1 — Full‑text search with ABAC filtering

**As a** user
**I want** to search within documents I have access to
**So that** I get relevant results only

**AC**

1. Endpoint: `POST /api/v1/search` with body `{ query, filters?, page?, pageSize? }`.
2. Search engine (OpenSearch) returns candidate document IDs and snippets; server filters candidates against DB ABAC policy prior to returning results.
3. No leakage: documents denied by DB filter are not in final results even if present in search index.
4. Snippets must redact sensitive phrases when PII flagged by classifier.
5. Rate limit per user: default 60 queries/min; configurable per tenant.
6. Search performance: P95 < 500ms for corpora up to 100k docs under modest load.

**Edge**

* Search index inconsistent with DB (race): always use DB as source of truth and filter accordingly.

---

## Epic D – Authentication & Gateway

### US D.1 — Cognito authorizer & token forwarding

**As a** system
**I want** API Gateway to validate JWT tokens and forward user context

**AC**

1. API Gateway must be configured with Cognito JWT authorizer; it rejects invalid/expired tokens (401).
2. Gateway forwards Authorization header to backend and sets `x-user-claims` (JSON) header signed by API Gateway if desired.
3. Clock skew tolerance 5min.
4. Token refresh via Cognito hosted UI supported.

---

## Epic E – Audit & Logging

### US E.1 — Immutable audit trail

**As a** compliance officer
**I want** all ABAC decisions and administrative changes logged immutably

**AC**

1. All allow/deny decisions logged to CloudWatch Logs and archived to S3 (append‑only) daily.
2. Logs include `actorId, roles, action, targetId, timestamp, decision, reason, requestId`.
3. Logs retention policy configurable (default 1 year), archive to Glacier if needed.
4. Admin policy changes are versioned and stored in Git (Terraform/Policy repo) and audit entries link to commit id.

---

## Non‑Functional Requirements (NFR)

* **Security:** TLS everywhere; secrets in Secrets Manager; KMS encryption for S3 & RDS; least privilege on IAM roles.
* **Availability:** Read SLA target 99.5% under expected load.
* **Performance:** Metadata endpoints P95 < 300ms; Fulltext search P95 < 500ms at scale defined.
* **Scalability:** Services horizontally scalable on ECS Fargate with autoscaling by CPU/RPS.
* **Privacy:** PII requires masking in logs and redaction in search snippets.

---

## Test Cases (high level)

* Upload happy path + resume + duplicate checksum
* ABAC deny path: user tries to access document outside allowed roles
* Search returns only accessible docs
* Malicious token (bad signature) rejected
* Admin updates ABAC rules and effects are immediate
* Disaster recovery: RDS snapshot restore test

---

*import into Jira/Trello.*

