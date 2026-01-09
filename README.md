# EU AI Act Compliance Assistant
## Self-Correcting Multi-Agent RAG System

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![ChromaDB](https://img.shields.io/badge/VectorDB-Chroma-yellow.svg)](https://www.trychroma.com/)
[![Groq](https://img.shields.io/badge/LLM-Groq-green.svg)](https://groq.com/)

A production-grade, multi-agent Retrieval-Augmented Generation (RAG) system designed to provide accurate, citation-backed answers about the **Official EU AI Act (Regulation 2024/1689)**.

---

## Table of Contents
1. [Project Overview](#-project-overview)
2. [Key Features](#-key-features)
3. [System Architecture](#-system-architecture)
4. [Data Processing Pipeline](#-data-processing-pipeline)
5. [Multi-Agent Framework](#-multi-agent-framework)
6. [Tech Stack](#️-tech-stack)
7. [Project Structure](#-project-structure)
8. [Installation](#️-installation)
9. [Usage](#-usage)
10. [Configuration](#-configuration)
11. [Legal Disclaimer](#-legal-disclaimer)

---

## 🚀 Project Overview

### The Problem: AI Hallucinations in Legal Domains
Traditional RAG systems suffer from critical weaknesses in high-stakes legal applications:

| Problem | Description | Risk Level |
|---------|-------------|------------|
| **Hallucinations** | LLMs fabricate regulatory requirements that don't exist | 🔴 Critical |
| **Context Pollution** | Retrieval of loosely related articles distracts generation | 🟠 High |
| **Citation Drift** | Models cite incorrect articles for valid legal points | 🟠 High |
| **Synthesis Errors** | Combining information from different contexts inappropriately | 🟡 Medium |

### The Solution: Self-Correcting Multi-Agent Architecture
This system addresses these issues through a **4-tier agentic pipeline** that prioritizes **precision over fluency**:

1. **Strict Relevance Pre-Filtering**: Every retrieved chunk is evaluated by an LLM before answer synthesis
2. **Citation-Enforced Generation**: The generator is constrained to cite specific Articles, Recitals, or Annexes
3. **Claim-Level Fact-Checking**: A dedicated verification agent decomposes answers into individual claims and validates each against source documents
4. **Confidence Scoring**: Each answer receives a quantified confidence score based on source support

---

## ✨ Key Features

### Document Coverage
- **106 Articles**: Full provisions of the EU AI Act
- **180 Recitals**: Contextual and interpretive guidance
- **13 Annexes**: Technical classifications and requirements
- **Bilingual Support**: Complete English (EN) and German (DE) versions
- **Instant Language Switching**: Toggle between languages with real-time UI localization

### Retrieval Intelligence
| Preset | Top-K | Use Case |
|--------|-------|----------|
| **Quick** | 5 | Fast overviews, simple lookups |
| **Balanced** | 10 | Production standard, recommended |
| **Thorough** | 20 | Deep legal analysis, comprehensive review |

### Self-Correction Capabilities
- **Hallucination Detection**: Claims without source support are flagged and removed
- **Confidence Thresholds**: Answers below 70% confidence are marked as potentially unreliable
- **Claim Decomposition**: Complex answers are broken into verifiable atomic statements
- **Source Traceability**: Every factual statement maps to a specific document chunk

### User Interface
- **Professional Minimalist Design**: Clean, distraction-free interface
- **Localized Interface**: Fully translated UI for both English and German users
- **Real-time Pipeline Visualization**: See each step of the RAG process
- **Citation Badges**: Automatic extraction and display of legal references
- **Query History**: Quick access to previous searches

---

## 🏗️ System Architecture

### High-Level Pipeline Flow
```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           USER QUERY                                        │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STAGE 1: RETRIEVAL                                                         │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │  Query → Embedding (MiniLM-L6) → ChromaDB Search → Top-K Candidates  │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│  Collections: articles_{lang}, recitals_{lang}, annexes_{lang} (EN/DE)      │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STAGE 2: RELEVANCE FILTERING                                               │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │  LLM Agent scores each chunk 0-10, discards score < 7                │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│  Output: Filtered chunks with relevance justification                       │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STAGE 3: ANSWER GENERATION                                                 │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │  Citation-aware synthesis with strict source adherence               │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│  Constraints: [Article X], [Annex Y], [Recital Z] citation format          │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STAGE 4: FACT-CHECKING (Self-Correction)                                   │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │  Claim extraction → Source matching → Confidence scoring             │  │
│  └──────────────────────────────────────────────────────────────────────┘  │
│  Actions: Verify claims, remove hallucinations, calculate confidence        │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         VERIFIED ANSWER                                     │
│  • Final response with only high-confidence claims                          │
│  • Source citations for provenance                                          │
│  • Confidence score (0-100%)                                                │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 📊 Data Processing Pipeline

### Stage 1: HTML Parsing (`src/parser.py`)
The raw EU AI Act HTML is parsed using BeautifulSoup to extract:
- **Recitals**: Identified by `id="rct_*"` pattern
- **Articles**: Identified by `id="art_*"` pattern with chapter/section hierarchy
- **Annexes**: Identified by `id="anx_*"` pattern

Output: Structured JSON with metadata preservation.

### Stage 2: Intelligent Chunking (`src/chunker.py`)

#### Configuration Parameters
| Parameter | Value | Purpose |
|-----------|-------|---------|
| `MAX_ARTICLE_TOKENS` | 1000 | Maximum tokens per chunk |
| `OVERLAP_TOKENS` | 75 | Context overlap between chunks |
| `RECITAL_TARGET_MIN` | 300 | Minimum tokens for recital groups |
| `RECITAL_TARGET_MAX` | 700 | Maximum tokens for recital groups |
| `TOKEN_ENCODING` | cl100k_base | OpenAI tokenizer for accuracy |

#### Chunking Strategies

**Articles:**
1. **Complete Preservation**: Articles under 1000 tokens kept intact
2. **Paragraph-Level Split**: Long articles split by legal paragraph markers `(a)`, `(b)`, `1.`, `2.`
3. **Forced Split**: Oversized paragraphs split at sentence boundaries with 75-token overlap

**Recitals:**
- Grouped semantically to reach 300-700 token target
- Individual recitals preserved when sufficiently long
- Groups maintain logical coherence

**Annexes:**
- Technical lists and classifications preserved as complete units
- Large annexes split by section markers

### Stage 3: Vector Embedding (`src/embeddings.py`)

| Collection | Language | Content |
|------------|----------|---------|
| `articles_en` | English | All article chunks |
| `articles_de` | German | All article chunks |
| `recitals_en` | English | Recital groups |
| `recitals_de` | German | Recital groups |
| `annexes_en` | English | Annex content |
| `annexes_de` | German | Annex content |

All collections are dynamically selected based on the user's language preference (`pipeline.query(..., language='de')`).

**Embedding Model**: `all-MiniLM-L6-v2`
- 384-dimensional dense vectors
- Optimized for semantic similarity
- Fast inference for real-time retrieval

---

## 🤖 Multi-Agent Framework

### Agent Architecture

All agents inherit from `BaseAgent` which provides:
- Groq SDK client initialization
- Standardized LLM calling with JSON mode support
- Error handling and fallback mechanisms

### Relevance Agent (`src/rag_agents/relevance_agent.py`)

**Purpose**: Filter retrieved chunks to prevent context pollution

**Scoring Guidelines**:
| Score | Meaning |
|-------|---------|
| 9-10 | Directly answers the query with specific information |
| 7-8 | Provides relevant context or related information |
| 5-6 | Mentions relevant concepts but doesn't answer query |
| 3-4 | Tangentially related |
| 0-2 | Not relevant |

**Threshold**: Only chunks with score ≥ 7 proceed to generation

**Configuration**:
- Model: `gpt-oss-120b`
- Temperature: 0.1 (low for consistency)
- **Language Aware**: Uses language-specific system prompts

### Generator Agent (`src/rag_agents/generator_agent.py`)

**Purpose**: Synthesize answers with strict citation enforcement

**Critical Rules** (enforced via prompt):
1. Every factual claim MUST come from a source document
2. Do not make inferences beyond what sources explicitly state
3. Do not combine information from different contexts
4. When unsure, state "The provided documents do not specify..."

**Citation Format**: `[Article X]`, `[Annex Y]`, `[Recital Z]`

**Configuration**:
- Model: `gpt-oss-120b`
- Temperature: 0.3 (slightly higher for natural language)
- **Language Aware**: Generates responses in the user's selected language

### Fact-Checker Agent (`src/rag_agents/fact_checker_agent.py`)

**Purpose**: Verify every claim in the generated answer

**Verification Process**:
1. Extract all factual claims from the answer
2. For each claim, search for supporting evidence in source chunks
3. Assign confidence scores:

| Confidence | Meaning |
|------------|---------|
| 95-100 | Exact quote or direct paraphrase |
| 80-94 | Clearly supported, minor paraphrasing |
| 70-79 | Reasonably supported, some interpretation |
| 50-69 | Weakly supported, significant interpretation |
| 0-49 | NOT SUPPORTED - potential hallucination |

**Output**:
- Verified answer with only high-confidence claims
- List of removed/flagged claims
- Overall confidence score
- Safety assessment (safe if confidence ≥ 70%)

**Configuration**:
- Model: `gpt-oss-120b`
- Temperature: 0.0 (zero for strict verification)

---

## 🛠️ Tech Stack

| Component | Technology | Version/Model | Purpose |
|-----------|-----------|---------------|---------|
| **LLM Engine** | Groq | `gpt-oss-120b` | All agent reasoning |
| **Embeddings** | HuggingFace | `all-MiniLM-L6-v2` | Semantic vectorization |
| **Vector Database** | ChromaDB | Latest | Persistent vector storage |
| **Orchestration** | LangChain | Latest | Document handling, embeddings |
| **Tokenization** | tiktoken | `cl100k_base` | Accurate token counting |
| **HTML Parsing** | BeautifulSoup4 | Latest | Legislative text extraction |
| **UI Framework** | Streamlit | Latest | Web interface |
| **Model Selection** | UI Dropdown | Dynamic | Switch between Llama 3, Qwen, etc. |

---

## 📁 Project Structure

```
EU AI RAG/
├── config/
│   └── .env                          # API keys (GROQ_API_KEY)
├── data/
│   ├── raw/                          # Original HTML files
│   │   ├── EU AI Act text - English.html
│   │   └── EU AI Act text - German.html
│   ├── parsed/                       # Structured JSON
│   │   ├── eu_ai_act_structured_en.json
│   │   └── eu_ai_act_structured_de.json
│   ├── chunks/                       # Processed chunks
│   │   ├── articles_en.json
│   │   ├── articles_de.json
│   │   ├── recitals_en.json
│   │   ├── recitals_de.json
│   │   ├── annexes_en.json
│   │   └── annexes_de.json
│   └── vectors/                      # ChromaDB collections
│       ├── articles_en/
│       ├── articles_de/
│       ├── recitals_en/
│       ├── recitals_de/
│       ├── annexes_en/
│       └── annexes_de/
├── src/
│   ├── app/
│   │   └── streamlit_app.py          # Main UI application
│   ├── rag_agents/
│   │   ├── __init__.py
│   │   ├── base_agent.py             # Abstract agent class
│   │   ├── relevance_agent.py        # Chunk filtering
│   │   ├── generator_agent.py        # Answer synthesis
│   │   ├── fact_checker_agent.py     # Claim verification
│   │   └── prompts.py                # All prompt templates
│   ├── parser.py                     # HTML → JSON extraction
│   ├── chunker.py                    # Intelligent text chunking
│   ├── embeddings.py                 # Offline ingestion: creates ChromaDB vectors
│   ├── embedding_generator.py        # Runtime: generates embeddings for user queries
│   ├── vector_db.py                  # ChromaDB interface
│   └── rag_pipeline.py               # Main orchestrator
├── scripts/
│   └── verify_bilingual.py           # Verification script for language support
├── requirements.txt
├── README.md
└── PROJECT_REPORT.md
```

---

## 🛠️ Installation

### Prerequisites
- Python 3.10 or higher
- [Groq API Key](https://console.groq.com/keys)

### Step 1: Clone Repository
```bash
git clone <repository-url>
cd "EU AI RAG"
```

### Step 2: Create Virtual Environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment
Create `config/.env`:
```env
GROQ_API_KEY=gsk_your_api_key_here
```

### Step 5: Initialize Vector Database (Optional)
If `data/vectors/` is empty or you want to rebuild:
```bash
# Parse HTML to JSON
python src/parser.py

# Chunk documents
python src/chunker.py

# Create embeddings
python src/embeddings.py
```

---

## 🖥️ Usage

### Launch Application
```bash
streamlit run src/app/streamlit_app.py
```

### Interface Overview
1. **Sidebar**:
   - **Language Selector**: Toggle between Deutsch (DE) and English (EN)
   - **Model Selection**: Dynamically swap LLMs for each agent
   - Retrieval Presets: Quick/Balanced/Thorough
   - Advanced Settings: Manual Top-K, Fact-checking toggle
   - Recent Queries: Quick history access

2. **Main Area**:
   - Search input with character limit (500)
   - Pipeline metrics (time, confidence, chunks)
   - Answer with citations
   - Source document viewer

### Example Queries
- "What are the prohibited AI practices under the EU AI Act?"
- "What are the requirements for high-risk AI systems?"
- "What penalties apply for non-compliance?"
- "What is the definition of an AI system?"

---

## ⚙️ Configuration

### Retrieval Settings
Adjust in `src/rag_pipeline.py`:
```python
def query(self, user_query: str, top_k: int = 10, enable_fact_checking: bool = True):
```

### Chunking Parameters
Adjust in `src/chunker.py`:
```python
MAX_ARTICLE_TOKENS = 1000
OVERLAP_TOKENS = 75
RECITAL_TARGET_MIN = 300
RECITAL_TARGET_MAX = 700
```

### Agent Models
 Models can now be selected dynamically via the Streamlit UI Sidebar. The available options include:
 - `llama-3.1-8b-instant`
 - `llama-3.3-70b-versatile`
 - `qwen/qwen3-32b`
 - `moonshotai/kimi-k2-instruct-0905`
 - `openai/gpt-oss-120b` (Default)
 
 Defaults are defined in individual agent files:
 ```python
def __init__(self, model: str = "openai/gpt-oss-120b"):
```

---

## ⚖️ Legal Disclaimer

This tool is for **informational and research purposes only**. 

- Based on the **Official Journal of the European Union** version of **Regulation (EU) 2024/1689**
- Does NOT constitute legal advice
- Users should consult qualified legal professionals for compliance matters
- AI-generated answers may contain errors despite self-correction mechanisms

---

## 📜 License

This project is provided for educational and research purposes.

---

*Built as part of Advanced Agentic AI Research - January 2026*
