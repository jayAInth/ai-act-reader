import os
import json
from bs4 import BeautifulSoup
import re

# File paths
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def clean_text(text):
    if not text:
        return ""
    # Remove extra whitespace and newlines
    return re.sub(r'\s+', ' ', text).strip()

def parse_section(soup, language="en"):
    """
    Parses the HTML soup and returns structured data.
    """
    data = {
        "metadata": {
            "title": "Regulation (EU) 2024/1689 (AI Act)",
            "language": language,
        },
        "recitals": [],
        "articles": [],
        "annexes": []
    }

    # Extract Recitals
    recitals = soup.find_all('div', id=re.compile(r'^rct_\d+'))
    print(f"Found {len(recitals)} recitals.")
    
    for rct in recitals:
        rct_id = rct.get('id')
        text_content = ""
        rows = rct.find_all('tr')
        if rows:
            for row in rows:
                cols = row.find_all('td')
                if len(cols) > 1:
                    text_content += clean_text(cols[-1].get_text()) + " "
        else:
             text_content = clean_text(rct.get_text())
        
        data["recitals"].append({
            "id": rct_id,
            "text": text_content.strip()
        })

    # Extract Articles
    articles = soup.find_all('div', id=re.compile(r'^art_\d+'))
    print(f"Found {len(articles)} articles.")

    for art in articles:
        art_id = art.get('id')
        
        art_num_tag = art.find('p', class_='oj-ti-art')
        art_title_tag = art.find('p', class_='oj-sti-art')
        
        art_num = clean_text(art_num_tag.get_text()) if art_num_tag else "Unknown"
        art_title = clean_text(art_title_tag.get_text()) if art_title_tag else ""
        
        content_text = ""
        for child in art.children:
            if child.name in ['p', 'div', 'table']:
                text = clean_text(child.get_text())
                if text and text not in [art_num, art_title]:
                     content_text += text + "\n"
        
        paragraphs = []
        para_divs = art.find_all('div', id=re.compile(r'^\d+\.\d+'))
        
        if para_divs:
            for p_div in para_divs:
                 paragraphs.append(clean_text(p_div.get_text()))
        else:
            paragraphs.append(content_text.strip())

        # Find Parent Chapter/Title
        chapter_title = ""
        parent = art.parent
        while parent:
            if parent.get('id', '').startswith('cpt_'):
                cpt_tag = parent.find('p', class_='oj-ti-section-1')
                if cpt_tag:
                    chapter_title = clean_text(cpt_tag.get_text())
                
                title_div = parent.find('div', class_='eli-title')
                if title_div:
                    chapter_title += " - " + clean_text(title_div.get_text())
                break
            parent = parent.parent

        data["articles"].append({
            "id": art_id,
            "number": art_num,
            "title": art_title,
            "chapter": chapter_title,
            "content": content_text.strip(),
            "paragraphs": paragraphs
        })

    # Extract Annexes
    annexes = soup.find_all('div', id=re.compile(r'^anx_.*'))
    print(f"Found {len(annexes)} annexes.")
    
    for anx in annexes:
        anx_id = anx.get('id')
        text = clean_text(anx.get_text())
        
        data["annexes"].append({
            "id": anx_id,
            "content": text
        })
    
    return data

def process_file(input_path, output_path, language):
    print(f"Processing {input_path}...")
    with open(input_path, 'r', encoding='utf-8') as f:
        soup = BeautifulSoup(f, 'html.parser')
    
    data = parse_section(soup, language)
    data["metadata"]["source_file"] = os.path.basename(input_path)
    data["metadata"]["total_recitals"] = len(data["recitals"])
    data["metadata"]["total_articles"] = len(data["articles"])
    data["metadata"]["total_annexes"] = len(data["annexes"])

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"Saved structured data to {output_path}")

if __name__ == "__main__":
    files_to_process = [
        {
            "input": "EU AI Act text - English.html",
            "output": "eu_ai_act_structured_en.json",
            "lang": "en"
        },
        {
            "input": "EU AI Act text - German.html",
            "output": "eu_ai_act_structured_de.json",
            "lang": "de"
        }
    ]

    raw_data_dir = os.path.join(BASE_DIR, "data", "raw")

    for item in files_to_process:
        file_path = os.path.join(raw_data_dir, item["input"])
        output_path = os.path.join(BASE_DIR, "data", "parsed", item["output"])
        
        if os.path.exists(file_path):
            process_file(file_path, output_path, item["lang"])
        else:
            print(f"File not found: {file_path}")
