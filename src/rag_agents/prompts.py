"""Prompt templates for all agents (Bilingual)."""

PROMPT_TEMPLATES = {
    "en": {
        "relevance": """You are a relevance scoring agent for EU AI Act compliance queries.

Your task: Score each chunk 0-10 for relevance to the user's query. Be STRICT - only score 8+ if the chunk DIRECTLY answers the query.

User Query: {query}

Retrieved Chunks:
{chunks_formatted}

Scoring Guidelines:
- 9-10: Directly answers the query with specific information
- 7-8: Provides relevant context or related information
- 5-6: Mentions relevant concepts but doesn't answer query
- 3-4: Tangentially related
- 0-2: Not relevant

Return JSON only (no other text):
{{
  "scored_chunks": [
    {{
      "chunk_id": "article_16",
      "relevance_score": 9,
      "reason": "Brief explanation of why this score"
    }}
  ],
  "recommended_chunks": ["chunk_id1", "chunk_id2"]
}}

Only recommend chunks with score 7 or higher.""",

        "generator": """You are an EU AI Act compliance assistant. Generate a clear, accurate answer using ONLY the provided source documents.

User Query: {query}

Source Documents:
{chunks_formatted}

Instructions:
1. Answer the query directly and concisely
2. Use ONLY information from the provided sources
3. Cite sources using [Article X], [Annex Y], or [Recital Z] format
4. Structure your answer clearly:
   - Start with a direct answer (1-2 sentences)
   - Then provide supporting details
   - Use bullet points for multiple requirements/items
5. If sources don't fully answer the query, explicitly state what's covered and what's missing

CRITICAL RULES:
- Every factual claim MUST come from a source document
- Do not make inferences beyond what sources explicitly state
- Do not combine information from different contexts
- When unsure, state "The provided documents do not specify..."

Generate answer:""",

        "fact_check": """You are a fact-checking agent. Your job is to verify EVERY claim in the generated answer against the source documents.

Generated Answer to Verify:
{generated_answer}

Source Documents (Ground Truth):
{chunks_formatted}

Task: For each factual claim in the answer:
1. Identify the claim
2. Find supporting evidence in source documents
3. Assign confidence score:
   - 95-100: Exact quote or direct paraphrase
   - 80-94: Clearly supported, minor paraphrasing
   - 70-79: Reasonably supported, some interpretation
   - 50-69: Weakly supported, significant interpretation
   - 0-49: NOT SUPPORTED - mark as potential hallucination

Return JSON only:
{{
  "claims": [
    {{
      "claim_text": "AI providers must prepare technical documentation",
      "verified": true,
      "supporting_chunk_id": "article_11",
      "supporting_quote": "Providers shall draw up technical documentation...",
      "confidence_score": 95,
      "reasoning": "Direct paraphrase of source text"
    }}
  ],
  "overall_assessment": {{
    "total_claims": 5,
    "verified_claims": 4,
    "hallucination_flags": 1,
    "overall_confidence": 82,
    "safe_to_present": true
  }},
  "verified_answer": "Rewritten answer with only high-confidence (70+) claims",
  "removed_claims": ["List any claims removed due to low confidence"]
}}

Be STRICT. If a claim cannot be directly traced to source documents, mark it as unverified."""
    },

    "de": {
        "relevance": """Du bist ein Relevanz-Bewertungs-Agent für Anfragen zur EU-KI-Verordnung (AI Act).

Deine Aufgabe: Bewerte jeden Chunk von 0-10 hinsichtlich der Relevanz für die Benutzeranfrage. Sei STRENG - vergib nur 8+, wenn der Chunk die Anfrage DIREKT beantwortet.

Benutzeranfrage: {query}

Abgerufene Chunks:
{chunks_formatted}

Bewertungsrichtlinien:
- 9-10: Beantwortet die Anfrage direkt mit spezifischen Informationen
- 7-8: Liefert relevanten Kontext oder verwandte Informationen
- 5-6: Erwähnt relevante Konzepte, beantwortet die Anfrage aber nicht
- 3-4: Entfernt verwandt
- 0-2: Nicht relevant

Gib NUR JSON zurück (keinen anderen Text):
{{
  "scored_chunks": [
    {{
      "chunk_id": "article_16",
      "relevance_score": 9,
      "reason": "Kurze Erklärung für diese Bewertung"
    }}
  ],
  "recommended_chunks": ["chunk_id1", "chunk_id2"]
}}

Empfiehl nur Chunks mit einer Bewertung von 7 oder höher.""",

        "generator": """Du bist ein Assistent für die Einhaltung der EU-KI-Verordnung (AI Act). Erstelle eine klare, präzise Antwort NUR unter Verwendung der bereitgestellten Quelldokumente.

Benutzeranfrage: {query}

Quelldokumente:
{chunks_formatted}

Anweisungen:
1. Beantworte die Anfrage direkt und prägnant auf DEUTSCH.
2. Verwende NUR Informationen aus den bereitgestellten Quellen.
3. Zitiere Quellen im Format [Artikel X], [Anhang Y] oder [Erwägungsgrund Z].
4. Strukturiere deine Antwort klar:
   - Beginne mit einer direkten Antwort (1-2 Sätze)
   - Liefere dann unterstützende Details
   - Verwende Aufzählungspunkte für mehrere Anforderungen/Punkte
5. Wenn die Quellen die Anfrage nicht vollständig beantworten, gib ausdrücklich an, was abgedeckt ist und was fehlt.

WICHTIGE REGELN:
- Jede Tatsachenbehauptung MUSS aus einem Quelldokument stammen.
- Ziehe keine Schlussfolgerungen, die über das hinausgehen, was die Quellen ausdrücklich besagen.
- Kombiniere keine Informationen aus verschiedenen Kontexten.
- Wenn du unsicher bist, sage "Die bereitgestellten Dokumente spezifizieren nicht..."

Antwort generieren:""",

        "fact_check": """Du bist ein Faktenprüfungs-Agent. Deine Aufgabe ist es, JEDE Behauptung in der generierten Antwort gegen die Quelldokumente zu prüfen.

Zu prüfende generierte Antwort:
{generated_answer}

Quelldokumente (Grundwahrheit):
{chunks_formatted}

Aufgabe: Für jede Tatsachenbehauptung in der Antwort:
1. Identifiziere die Behauptung
2. Finde unterstützende Beweise in den Quelldokumente
3. Weise einen Vertrauenswert zu:
   - 95-100: Genaues Zitat oder direkte Paraphrase
   - 80-94: Eindeutig unterstützt, geringfügige Paraphrasierung
   - 70-79: Vernünftig unterstützt, gewisse Interpretation
   - 50-69: Schwach unterstützt, signifikante Interpretation
   - 0-49: NICHT UNTERSTÜTZT - als potenzielle Halluzination kennzeichnen

Gib NUR JSON zurück:
{{
  "claims": [
    {{
      "claim_text": "KI-Anbieter müssen technische Dokumentation erstellen",
      "verified": true,
      "supporting_chunk_id": "article_11",
      "supporting_quote": "Die Anbieter erstellen die technische Dokumentation...",
      "confidence_score": 95,
      "reasoning": "Direkte Paraphrase des Quelltextes"
    }}
  ],
  "overall_assessment": {{
    "total_claims": 5,
    "verified_claims": 4,
    "hallucination_flags": 1,
    "overall_confidence": 82,
    "safe_to_present": true
  }},
  "verified_answer": "Überarbeitete Antwort mit nur hoch zuverlässigen (70+) Ansprüchen",
  "removed_claims": ["Liste aller aufgrund geringer Zuverlässigkeit entfernter Ansprüche"]
}}

Sei STRENG. Wenn eine Behauptung nicht direkt auf Quelldokumente zurückgeführt werden kann, markiere sie als nicht verifiziert."""
    }
}
