# Plagiarism Analyzer
> A Python-based tool to detect textual similarity across multiple documents using NLP and custom string processing algorithms.

![Python](https://img.shields.io/badge/Python-3.10-blue)
![NLP](https://img.shields.io/badge/NLP-Custom%20Algorithm-orange)
![Status](https://img.shields.io/badge/Status-Complete-brightgreen)

---

## Overview

This tool detects plagiarism by comparing multiple documents against each other using a custom similarity algorithm built on NLP and advanced string processing techniques. It preprocesses text through tokenization and stopword removal, calculates pairwise similarity scores, and generates detailed reports highlighting matching content segments — enabling fast and reliable identification of duplicate or paraphrased material.

---

## Technologies Used

| Tool | Purpose |
|------|---------|
| Python 3.10 | Core language |
| NLP | Text preprocessing and analysis |
| Custom Similarity Algorithm | Pairwise document comparison |
| String Processing | Tokenization, stopword removal, matching |

---

## Features

- **Multi-document comparison** — compares all documents against each other in one run
- **Text preprocessing** — tokenization and stopword removal for accurate comparison
- **Custom similarity algorithm** — built from scratch using advanced string processing
- **Similarity percentage** — outputs a clear score for each document pair
- **Detailed reports** — highlights matching content segments for easy review
- **Optimized for scale** — efficient algorithmic design for large document processing

---

## How It Works

1. All documents are loaded from the input folder
2. Text is preprocessed — lowercased, tokenized, stopwords removed
3. Custom similarity algorithm compares each document pair
4. Similarity scores are calculated as percentages
5. A detailed report is generated highlighting matching segments
6. Results are saved to the output folder

---

## Project Structure

```
plagiarism-analyzer/
│
├── main.py                  # Main script
├── similarity.py            # Custom similarity algorithm
├── preprocessor.py          # Tokenization and stopword removal
├── input/                   # Place documents here
├── output/                  # Similarity reports saved here
└── README.md
```

---

## How to Run

```bash
# Clone the repo
git clone https://github.com/jhanavirr-126/plagiarism-analyzer.git
cd plagiarism-analyzer

# No external dependencies required — uses Python standard library
# Place your .txt documents in the input/ folder

# Run
python main.py

# Check output/ folder for similarity report
```

---

## Sample Output

```
Document Pair              Similarity Score
doc1.txt vs doc2.txt       87.3%  ⚠️ High similarity detected
doc1.txt vs doc3.txt       12.1%  ✅ Low similarity
doc2.txt vs doc3.txt       45.6%  ⚠️ Moderate similarity
```

---

## Key Learnings

- Built a similarity detection algorithm from scratch without relying on external ML libraries
- Applied NLP preprocessing techniques including tokenization and stopword filtering
- Optimized algorithm for performance on large documents through efficient string operations
- Gained understanding of text similarity metrics used in real-world plagiarism detection systems

---

## Use Cases

- Academic integrity checking
- Research paper verification
- Content originality detection
- Legal document comparison

---

## Future Improvements

- Add TF-IDF and cosine similarity for more accurate scoring
- Support PDF and DOCX file formats
- Build a web interface using Flask
- Add semantic similarity using sentence transformers

---

## Author

**Jhanavi R R**  
B.E. Computer Science & Data Science | KNS Institute of Technology, Bangalore  
GitHub: [github.com/jhanavirr-126](https://github.com/jhanavirr-126)  
Email: jhanavirr126@gmail.com
