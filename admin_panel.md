# Django Admin Panel – Database Tables Overview

This document describes the purpose and role of each table displayed in the Django Admin panel.  
The system is designed around **AI-powered document processing**, **OCR**, and **insurance policy management**.

---

## 1. ACCOUNTS

### Users
Stores all system users.

**Purpose:**
- Authentication and identity management
- Linked to roles, permissions, and actions across the system

**Key responsibilities:**
- Login credentials
- User profile data
- Permissions & group association

---

## 2. AI MODULE

### Agent Prompts
Stores AI prompt templates used by intelligent agents.

**Purpose:**
- Define reusable prompts for AI interactions
- Centralize prompt engineering logic

**Examples:**
- Document analysis prompts
- Insurance data extraction prompts
- Validation or summarization prompts

---

### Document Agents
Represents AI agents responsible for processing documents.

**Purpose:**
- Bind AI logic to document workflows
- Control which agent handles which document type

**Examples:**
- Insurance policy analyzer
- OCR validation agent
- Fraud detection agent

---

### OCR Data
Stores raw and processed OCR output.

**Purpose:**
- Persist extracted text from scanned documents
- Enable reprocessing and auditability

**Data may include:**
- Raw OCR text
- Confidence scores
- Language detection
- Bounding box metadata

---

### Processing Workflows
Defines step-by-step AI processing pipelines.

**Purpose:**
- Orchestrate OCR → AI → validation → storage
- Make the system modular and scalable

**Examples:**
- OCR → TOON Prompt → AI → JSON Output
- OCR → Data Cleaning → Insurance Mapping

---

### Test Data
Contains mock or sample data for testing AI behavior.

**Purpose:**
- Debug AI agents safely
- Validate prompt accuracy
- Benchmark token usage and costs

**Used for:**
- Development
- Demo scenarios
- Hackathon presentations

---

## 3. AUTHENTICATION & AUTHORIZATION

### Groups
Defines user roles and access control.

**Purpose:**
- Role-based access control (RBAC)
- Permission management

**Examples:**
- Admin
- AI Operator
- Auditor
- Viewer

---

## 4. DOCUMENTS

### Document Audits
Tracks all actions performed on documents.

**Purpose:**
- Full traceability and compliance
- Legal and audit requirements

**Tracks:**
- Who accessed a document
- What was changed
- When it happened
- Which AI agent was involved

---

### Documents
Main table storing uploaded documents.

**Purpose:**
- Central document repository

**Examples:**
- Insurance contracts
- Legal notices
- Scanned PDFs
- Images

**Linked to:**
- OCR Data
- AI Agents
- Processing Workflows

---

### Insurance Policies
Structured insurance policy data extracted by AI.

**Purpose:**
- Transform unstructured documents into structured data
- Enable search, analytics, and validation

**Typical fields:**
- Policy number
- Policy holder
- Vehicle details
- Coverage
- Expiry date
- Status

---

## Architecture Summary

- **Users & Groups** → control access
- **Documents** → raw input
- **OCR Data** → text extraction
- **AI Agents & Prompts** → intelligence layer
- **Processing Workflows** → orchestration
- **Insurance Policies** → business value
- **Document Audits** → compliance & trust

---

## Why This Design Matters

- ✅ Modular & scalable
- ✅ AI-cost optimized (TOON vs JSON prompts)
- ✅ Audit-ready
- ✅ Production-oriented architecture
