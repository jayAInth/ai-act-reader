import json
import os
import re
from pathlib import Path
import tiktoken

# Configuration
MAX_ARTICLE_TOKENS = 1000
OVERLAP_TOKENS = 75
TOKEN_ENCODING = "cl100k_base"
RECITAL_TARGET_MIN = 300
RECITAL_TARGET_MAX = 700

# Initialize tokenizer
try:
    encoder = tiktoken.get_encoding(TOKEN_ENCODING)
except Exception as e:
    print(f"Could not load tiktoken: {e}")
    print("Using approximation (install tiktoken for accuracy)")
    encoder = None

def count_tokens(text):
    """Count tokens using tiktoken or fallback."""
    if not text:
        return 0
    if encoder:
        return len(encoder.encode(text))
    else:
        # Better fallback for legal text: ~3.5 chars per token
        return int(len(text) / 3.5)

def ensure_directory(path):
    """Create directory if it doesn't exist."""
    if not os.path.exists(path):
        os.makedirs(path)

def load_json(path):
    """Load JSON file."""
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def save_json(data, path):
    """Save data to JSON file."""
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def split_text_respecting_boundaries(text, max_tokens, overlap=0):
    """
    Split text into chunks respecting sentence boundaries.
    
    Args:
        text: Text to split
        max_tokens: Maximum tokens per chunk
        overlap: Number of tokens to overlap between chunks
    
    Returns:
        List of dicts with 'content' and 'tokens' keys
    """
    # Split into sentences
    sentences = re.split(r'(?<=[.!?])\s+', text)
    if not sentences:
        return [{"content": text, "tokens": count_tokens(text)}]
    
    chunks = []
    current_chunk = []
    current_tokens = 0
    
    for sent in sentences:
        sent_tokens = count_tokens(sent)

        # Handle sentences that are too long individually
        if sent_tokens > max_tokens:
            # Try to split by clauses (commas, semicolons) first
            clauses = re.split(r'([,;])', sent)
            if len(clauses) > 1:
                # Reconstruct clauses with delimiters
                sub_sentences = []
                i = 0
                while i < len(clauses):
                    if i + 1 < len(clauses):
                        sub_sentences.append(clauses[i] + clauses[i+1])
                        i += 2
                    else:
                        sub_sentences.append(clauses[i])
                        i += 1
            else:
                # Split by words as fallback
                words = sent.split()
                sub_sentences = []
                current_sub = []
                current_sub_tokens = 0
                for word in words:
                    word_tokens = count_tokens(word + " ")
                    if current_sub_tokens + word_tokens > max_tokens and current_sub:
                        sub_sentences.append(" ".join(current_sub))
                        current_sub = [word]
                        current_sub_tokens = word_tokens
                    else:
                        current_sub.append(word)
                        current_sub_tokens += word_tokens
                if current_sub:
                    sub_sentences.append(" ".join(current_sub))

            # Process sub_sentences as individual sentences
            for sub_sent in sub_sentences:
                sub_sent_tokens = count_tokens(sub_sent)
                if current_tokens + sub_sent_tokens > max_tokens and current_chunk:
                    # Save current chunk
                    chunk_text = " ".join(current_chunk)
                    chunks.append({
                        "content": chunk_text,
                        "tokens": current_tokens
                    })

                    # Create overlap from end of previous chunk
                    if overlap > 0:
                        overlap_sents = []
                        overlap_token_count = 0

                        # Walk backwards through current_chunk to build overlap
                        for prev_sent in reversed(current_chunk):
                            prev_tokens = count_tokens(prev_sent)
                            if overlap_token_count + prev_tokens <= overlap:
                                overlap_sents.insert(0, prev_sent)
                                overlap_token_count += prev_tokens
                            else:
                                break

                        # Start new chunk with overlap + current sub_sentence
                        current_chunk = overlap_sents + [sub_sent]
                        current_tokens = count_tokens(" ".join(current_chunk))
                    else:
                        # No overlap, start fresh
                        current_chunk = [sub_sent]
                        current_tokens = sub_sent_tokens
                else:
                    current_chunk.append(sub_sent)
                    current_tokens += sub_sent_tokens
            continue  # Skip the original long sentence

        # Check if adding this sentence exceeds limit
        if current_tokens + sent_tokens > max_tokens and current_chunk:
            # Save current chunk
            chunk_text = " ".join(current_chunk)
            chunks.append({
                "content": chunk_text,
                "tokens": current_tokens
            })
            
            # Create overlap from end of previous chunk
            if overlap > 0:
                overlap_sents = []
                overlap_token_count = 0
                
                # Walk backwards through current_chunk to build overlap
                for prev_sent in reversed(current_chunk):
                    prev_tokens = count_tokens(prev_sent)
                    if overlap_token_count + prev_tokens <= overlap:
                        overlap_sents.insert(0, prev_sent)
                        overlap_token_count += prev_tokens
                    else:
                        break
                
                # Start new chunk with overlap + current sentence
                current_chunk = overlap_sents + [sent]
                current_tokens = count_tokens(" ".join(current_chunk))
            else:
                # No overlap, start fresh
                current_chunk = [sent]
                current_tokens = sent_tokens
        else:
            current_chunk.append(sent)
            current_tokens += sent_tokens
    
    # Don't forget last chunk
    if current_chunk:
        chunks.append({
            "content": " ".join(current_chunk),
            "tokens": current_tokens
        })
    
    return chunks

def split_article_into_paragraphs(content):
    """
    Split article content by legal paragraph markers.
    Tries multiple strategies in order of preference.
    """
    # Strategy 1: Numbered subpoints (a), (b), (c)
    if re.search(r'\([a-z]\)', content):
        parts = re.split(r'\n(?=\([a-z]\))', content)
        if len(parts) > 1:
            return [p.strip() for p in parts if p.strip()]
    
    # Strategy 2: Numbered points 1., 2., 3.
    if re.search(r'\n\d+\.\s', content):
        parts = re.split(r'\n(?=\d+\.\s)', content)
        if len(parts) > 1:
            return [p.strip() for p in parts if p.strip()]
    
    # Strategy 3: Double newlines
    parts = [p.strip() for p in content.split('\n\n') if p.strip()]
    if len(parts) > 1:
        return parts
    
    # Strategy 4: Return as single paragraph
    return [content]

def process_articles(articles, language):
    """Process articles into chunks."""
    processed = []
    skipped = 0
    
    for art in articles:
        # FILTER 1: Skip title-only entries (they have .tit_ in id)
        art_id = art.get('id', '')
        if '.tit_' in art_id:
            skipped += 1
            continue
        
        # FILTER 2: Skip entries with "Unknown" number
        art_number_raw = art.get('number', '')
        if art_number_raw == 'Unknown' or not art_number_raw:
            skipped += 1
            continue
        
        # FILTER 3: Skip entries with no content
        content = art.get('content', '').strip()
        if len(content) < 50:  # Less than 50 characters
            skipped += 1
            continue
        
        # Extract clean article number (remove "Article " prefix)
        art_num = art_number_raw.replace('Article ', '').strip()
        if not art_num:
            skipped += 1
            continue
        
        art_title = art.get('title', '').strip()
        chapter = art.get('chapter', '')
        
        # Build full article text
        full_text = f"Article {art_num}\n{art_title}\n\n{content}".strip()
        tokens = count_tokens(full_text)
        
        # Base metadata
        base_metadata = {
            "article_number": art_num,
            "article_title": art_title,
            "chapter": chapter,
            "section": art.get('section', ''),
            "total_article_tokens": tokens,
            "language": language,
            "regulatory_weight": "high" if any(
                keyword in art_title.lower() 
                for keyword in ["prohibited", "high-risk", "forbidden", "unacceptable", "penalty"]
            ) else "standard"
        }

        # Decision: Keep whole or split?
        if tokens <= MAX_ARTICLE_TOKENS:
            # Level 1: Article Complete
            processed.append({
                "chunk_id": f"article_{art_num}",
                "chunk_type": "article_complete",
                "content": full_text,
                "metadata": {
                    **base_metadata,
                    "tokens": tokens,
                    "has_overlap": False,
                    "chunking_method": "complete_article"
                }
            })
        else:
            # Level 2: Use existing paragraphs from data
            paragraphs = art.get('paragraphs', [])
            
            # If no paragraphs provided, fall back to splitting
            if not paragraphs:
                paragraphs = split_article_into_paragraphs(content)
            
            # Process each paragraph
            for i, para in enumerate(paragraphs):
                if not para.strip():
                    continue
                
                para_text = f"Article {art_num}\n{art_title}\n\n{para}"
                para_tokens = count_tokens(para_text)
                
                # If paragraph is too large, force split it
                if para_tokens > MAX_ARTICLE_TOKENS:
                    # Force aggressive split for large paragraphs
                    sub_chunks = split_text_respecting_boundaries(
                        para, 
                        int(MAX_ARTICLE_TOKENS * 0.9),  # Use 90% of max
                        OVERLAP_TOKENS
                    )
                    
                    for j, chunk in enumerate(sub_chunks):
                        processed.append({
                            "chunk_id": f"article_{art_num}_para_{i+1}_part_{j+1}",
                            "chunk_type": "article_paragraph",
                            "content": f"Article {art_num}\n{art_title}\n\n{chunk['content']}",
                            "metadata": {
                                **base_metadata,
                                "tokens": chunk['tokens'],
                                "paragraph_index": i+1,
                                "sub_part": j+1,
                                "has_overlap": j > 0,
                                "chunking_method": "paragraph_forced_split"
                            }
                        })
                else:
                    # Paragraph fits within limit
                    processed.append({
                        "chunk_id": f"article_{art_num}_para_{i+1}",
                        "chunk_type": "article_paragraph",
                        "content": para_text,
                        "metadata": {
                            **base_metadata,
                            "tokens": para_tokens,
                            "paragraph_index": i+1,
                            "has_overlap": False,
                            "chunking_method": "natural_paragraph"
                        }
                    })
    
    if skipped > 0:
        # print(f"  ℹ️  Skipped {skipped} duplicate/empty entries")
        pass
    
    return processed

def create_recital_chunk(group, numbers, language):
    """Create a recital group chunk."""
    content = "\n\n".join(group)
    return {
        "chunk_id": f"recital_{numbers[0]}_to_{numbers[-1]}" if len(numbers) > 1 else f"recital_{numbers[0]}",
        "chunk_type": "recital_group",
        "content": content,
        "metadata": {
            "recital_numbers": numbers,
            "language": language,
            "tokens": count_tokens(content),
            "group_size": len(numbers)
        }
    }

def process_recitals(recitals, language):
    """
    Process recitals into chunks, grouping small ones together.
    Target: 300-700 tokens per chunk.
    """
    processed = []
    current_group = []
    current_tokens = 0
    current_numbers = []
    
    for rec in recitals:
        rec_id = str(rec.get('id', '')).replace('rct_', '').replace('recital_', '')
        rec_text = rec.get('text', rec.get('content', ''))
        text = f"Recital ({rec_id}): {rec_text}"
        rec_tokens = count_tokens(text)
        
        # If single recital is already large, keep it alone
        if rec_tokens > RECITAL_TARGET_MAX:
            # Flush current group if any
            if current_group:
                processed.append(create_recital_chunk(current_group, current_numbers, language))
                current_group = []
                current_tokens = 0
                current_numbers = []
            
            # Add large recital as standalone
            processed.append({
                "chunk_id": f"recital_{rec_id}",
                "chunk_type": "recital_group",
                "content": text,
                "metadata": {
                    "recital_numbers": [rec_id],
                    "language": language,
                    "tokens": rec_tokens,
                    "group_size": 1
                }
            })
        # If adding this recital exceeds max, flush current group
        elif current_tokens + rec_tokens > RECITAL_TARGET_MAX and current_group:
            processed.append(create_recital_chunk(current_group, current_numbers, language))
            current_group = [text]
            current_tokens = rec_tokens
            current_numbers = [rec_id]
        else:
            current_group.append(text)
            current_tokens += rec_tokens
            current_numbers.append(rec_id)
    
    # Don't forget last group
    if current_group:
        processed.append(create_recital_chunk(current_group, current_numbers, language))
    
    return processed

def process_annexes(annexes, language):
    """Process annexes into chunks."""
    processed = []
    
    for annex in annexes:
        annex_id = str(annex.get('id', '')).replace('annex_', '').replace('ANNEX_', '')
        annex_title = annex.get('title', '')
        content = annex.get('content', '')
        
        # Try to split by numbered points: "1.", "2.", etc.
        points = re.split(r'\n(?=\d+\.\s)', content)
        
        # If no numbered points found, try lettered points: "(a)", "(b)"
        if len(points) == 1:
            points = re.split(r'\n(?=\([a-z]\))', content)
        
        # If still just one chunk, keep whole annex (if not too large)
        if len(points) == 1:
            chunk_content = f"ANNEX {annex_id}\n{annex_title}\n\n{content}".strip()
            chunk_tokens = count_tokens(chunk_content)
            
            if chunk_tokens <= MAX_ARTICLE_TOKENS * 1.5:  # Allow annexes to be slightly larger
                processed.append({
                    "chunk_id": f"annex_{annex_id}",
                    "chunk_type": "annex_complete",
                    "content": chunk_content,
                    "metadata": {
                        "annex_id": annex_id,
                        "annex_title": annex_title,
                        "language": language,
                        "tokens": chunk_tokens,
                        "regulatory_weight": "critical" if "high-risk" in content.lower() else "standard"
                    }
                })
            else:
                # Too large, force split
                sub_chunks = split_text_respecting_boundaries(content, MAX_ARTICLE_TOKENS, OVERLAP_TOKENS)
                for i, chunk in enumerate(sub_chunks):
                    processed.append({
                        "chunk_id": f"annex_{annex_id}_part_{i+1}",
                        "chunk_type": "annex_section",
                        "content": f"ANNEX {annex_id}\n{annex_title}\n\nPart {i+1}:\n{chunk['content']}",
                        "metadata": {
                            "annex_id": annex_id,
                            "annex_title": annex_title,
                            "part_number": i+1,
                            "language": language,
                            "tokens": chunk['tokens'],
                            "has_overlap": i > 0
                        }
                    })
            continue
        
        # Process each point
        for i, point in enumerate(points):
            if not point.strip():
                continue
            
            # Extract point number
            match = re.match(r'(\d+)\.\s', point)
            if match:
                point_num = match.group(1)
            else:
                # Try lettered point
                match = re.match(r'\(([a-z])\)', point)
                point_num = match.group(1) if match else f"part_{i+1}"
            
            chunk_content = f"ANNEX {annex_id}\n{annex_title}\n\nPoint {point_num}:\n{point.strip()}"
            chunk_tokens = count_tokens(chunk_content)
            
            # If point is too large, split it
            if chunk_tokens > MAX_ARTICLE_TOKENS:
                sub_chunks = split_text_respecting_boundaries(point, MAX_ARTICLE_TOKENS, OVERLAP_TOKENS)
                for j, sub in enumerate(sub_chunks):
                    processed.append({
                        "chunk_id": f"annex_{annex_id}_point_{point_num}_part_{j+1}",
                        "chunk_type": "annex_section",
                        "content": f"ANNEX {annex_id}\n{annex_title}\n\nPoint {point_num} (Part {j+1}):\n{sub['content']}",
                        "metadata": {
                            "annex_id": annex_id,
                            "annex_title": annex_title,
                            "point_number": point_num,
                            "sub_part": j+1,
                            "language": language,
                            "tokens": sub['tokens'],
                            "has_overlap": j > 0,
                            "regulatory_weight": "critical" if "high-risk" in sub['content'].lower() else "standard"
                        }
                    })
            else:
                processed.append({
                    "chunk_id": f"annex_{annex_id}_point_{point_num}",
                    "chunk_type": "annex_section",
                    "content": chunk_content,
                    "metadata": {
                        "annex_id": annex_id,
                        "annex_title": annex_title,
                        "point_number": point_num,
                        "language": language,
                        "tokens": chunk_tokens,
                        "regulatory_weight": "critical" if "high-risk" in chunk_content.lower() else "standard"
                    }
                })
    
    return processed

def validate_chunks(chunks):
    """Validate chunk quality."""
    issues = []
    
    for chunk in chunks:
        chunk_id = chunk.get('chunk_id', 'unknown')
        tokens = chunk.get('metadata', {}).get('tokens', 0)
        content = chunk.get('content', '')
        
        # Check token limits (more lenient: 50% grace)
        if tokens > MAX_ARTICLE_TOKENS * 1.5:
            issues.append(f"Chunk '{chunk_id}' exceeds max tokens: {tokens}")
        
        # Check for empty content
        if not content.strip():
            issues.append(f"Chunk '{chunk_id}' has empty content")
        
        # Check for very small chunks (reduced threshold)
        if tokens < 15:  # Less than 15 tokens is definitely wrong
            issues.append(f"Chunk '{chunk_id}' is very small: {tokens} tokens")
    
    return issues

def print_statistics(all_chunks, articles, recitals, annexes):
    """Print chunking statistics."""
    print("\n" + "="*60)
    print("CHUNKING STATISTICS")
    print("="*60)
    
    print(f"\nChunk Counts:")
    print(f"  Total chunks: {len(all_chunks)}")
    print(f"  Articles: {len(articles)}")
    print(f"  Recitals: {len(recitals)}")
    print(f"  Annexes: {len(annexes)}")
    
    token_counts = [c['metadata']['tokens'] for c in all_chunks]
    print(f"\nToken Distribution:")
    print(f"  Min: {min(token_counts)}")
    print(f"  Max: {max(token_counts)}")
    print(f"  Avg: {sum(token_counts) / len(token_counts):.0f}")
    print(f"  Total: {sum(token_counts):,}")
    
    # Chunk type breakdown
    type_counts = {}
    for chunk in all_chunks:
        chunk_type = chunk['chunk_type']
        type_counts[chunk_type] = type_counts.get(chunk_type, 0) + 1
    
    print(f"\nChunk Types:")
    for chunk_type, count in sorted(type_counts.items()):
        print(f"  {chunk_type}: {count}")
    
    # Token range distribution
    ranges = {
        "< 300": 0,
        "300-500": 0,
        "500-700": 0,
        "700-1000": 0,
        "> 1000": 0
    }
    for tokens in token_counts:
        if tokens < 300:
            ranges["< 300"] += 1
        elif tokens < 500:
            ranges["300-500"] += 1
        elif tokens < 700:
            ranges["500-700"] += 1
        elif tokens < 1000:
            ranges["700-1000"] += 1
        else:
            ranges["> 1000"] += 1
    
    print(f"\nToken Range Distribution:")
    for range_name, count in ranges.items():
        pct = (count / len(token_counts)) * 100 if token_counts else 0
        print(f"  {range_name}: {count} ({pct:.1f}%)")
    
    print("\n" + "="*60)

def main():
    """Main processing function."""
    print("\nStarting AI Act chunking process...\n")
    
    base_dir = Path(__file__).parent.parent
    data_dir = base_dir / "data" / "parsed"
    chunks_base_dir = base_dir / "data" / "chunks"
    
    # Files to process
    files = [
        {"input": "eu_ai_act_structured_en.json", "lang": "EN"},
        {"input": "eu_ai_act_structured_de.json", "lang": "DE"},
    ]
    
    # Create chunks directory once
    ensure_directory(chunks_base_dir)

    for item in files:
        input_path = data_dir / item["input"]
        if not input_path.exists():
            print(f"Skipping {input_path} (not found)")
            continue
        
        print(f"Processing {input_path.name}...")
        data = load_json(input_path)
        language = item["lang"]
        suffix = language.lower()
        
        # Process each section
        # print("  ⏳ Processing articles...")
        articles = process_articles(data.get("articles", []), language)
        
        # print("  ⏳ Processing recitals...")
        recitals = process_recitals(data.get("recitals", []), language)
        
        # print("  ⏳ Processing annexes...")
        annexes = process_annexes(data.get("annexes", []), language)
        
        # Combine all chunks
        all_chunks = articles + recitals + annexes
        
        # Validate chunks
        # print("\n  🔍 Validating chunks...")
        validation_issues = validate_chunks(all_chunks)
        if validation_issues:
            print(f"\n  ⚠️  Found {len(validation_issues)} validation issues:")
            for issue in validation_issues[:10]:  # Show first 10
                print(f"    - {issue}")
            if len(validation_issues) > 10:
                print(f"    ... and {len(validation_issues) - 10} more")
        else:
            # print("  ✓ All chunks validated successfully")
            pass
        
        # Save separate files with language suffix
        print(f"\n  Saving chunks to {chunks_base_dir} (suffix: _{suffix})...")
        save_json(articles, chunks_base_dir / f"articles_{suffix}.json")
        save_json(recitals, chunks_base_dir / f"recitals_{suffix}.json")
        save_json(annexes, chunks_base_dir / f"annexes_{suffix}.json")
        
        # Save metadata
        metadata = {
            "document_metadata": {
                "source": "EU AI Act",
                "regulation_number": "Regulation (EU) 2024/1689",
                "language": language,
                "version": "Official Journal version",
                "processed_date": "2026-01-03",
                "total_chunks": len(all_chunks),
                "breakdown": {
                    "articles": len(articles),
                    "recitals": len(recitals),
                    "annexes": len(annexes)
                },
                "configuration": {
                    "max_article_tokens": MAX_ARTICLE_TOKENS,
                    "overlap_tokens": OVERLAP_TOKENS,
                    "recital_target_min": RECITAL_TARGET_MIN,
                    "recital_target_max": RECITAL_TARGET_MAX,
                    "tokenizer": "tiktoken_cl100k_base" if encoder else "approximation"
                }
            }
        }
        save_json(metadata, chunks_base_dir / f"metadata_{suffix}.json")
        
        # Save chunk index
        chunk_index = {}
        for c in articles:
            chunk_index[c['chunk_id']] = {
                "file": f"articles_{suffix}.json",
                "type": c['chunk_type'],
                "tokens": c['metadata']['tokens']
            }
        for c in recitals:
            chunk_index[c['chunk_id']] = {
                "file": f"recitals_{suffix}.json",
                "type": c['chunk_type'],
                "tokens": c['metadata']['tokens']
            }
        for c in annexes:
            chunk_index[c['chunk_id']] = {
                "file": f"annexes_{suffix}.json",
                "type": c['chunk_type'],
                "tokens": c['metadata']['tokens']
            }
        
        save_json(chunk_index, chunks_base_dir / f"chunk_index_{suffix}.json")
        
        # Print statistics
        print_statistics(all_chunks, articles, recitals, annexes)
        
        print(f"\nDone! Processed {len(all_chunks)} chunks")
        print(f"Output directory: {chunks_base_dir}\n")

if __name__ == "__main__":
    main()
