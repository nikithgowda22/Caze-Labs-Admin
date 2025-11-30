# AI_website_chatbot

**AI_website_chatbot** is a web-based chatbot system designed to provide intelligent, context-aware responses on your website using advanced **Retrieval-Augmented Generation (RAG)** techniques.  
It integrates semantic search, embedding-based retrieval, and BM25 re-ranking to deliver highly relevant and accurate answers.

---

## 🚀 Features

- **Input Sitemap Processing** – Collects and indexes relevant link information automatically.  
- **Frontend:** Built using **HTML**, **CSS**, and **JavaScript** for seamless user interaction.  
- **Backend:** Developed in **Python** and integrated with **Crawl4AI** for data extraction and RAG processing.  
- **RAG Pipeline Components:**
  - LLM-based document chunking  
  - Azure Embeddings for semantic vector representation  
  - BM25-based re-ranking for precise retrieval  
- **Easy Integration** – Can be embedded into any website UI with minimal setup.  
- **Speech-to-Text (STT)** – Added feature for voice-based chatbot interaction. *(Commit: 719a3e9)*

---

## 🧠 Architecture Overview

The system uses a **RAG-based architecture** combining both semantic and keyword-based retrieval for optimal performance:

1. **Crawl & Index** – Crawl4AI collects and processes webpage data from sitemap URLs.  
2. **Chunking & Embedding** – Data is divided into meaningful chunks and embedded using Azure Embeddings.  
3. **Query & Retrieval** – User queries are semantically matched using ChromaDB and re-ranked with BM25.  
4. **Response Generation** – The most relevant content is passed to the LLM to generate contextual responses.

---

## ⚙️ Tech Stack

| Component | Technology |
|------------|-------------|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python (Flask / FastAPI) |
| Embeddings | Azure OpenAI Embeddings |
| Database | ChromaDB |
| Search Re-Ranker | BM25 |
| Web Crawler | Crawl4AI |
| Speech-to-Text | Web Speech API / Whisper Integration |

---

## 🧩 Recent Updates

| Commit ID | Description |
|------------|-------------|
| `719a3e9` | Added Speech-to-Text feature in frontend UI |
| `e2b4d11` | Updated ChromaDB paths and enhanced chatbot functionality |
| `1dde3b8` | Added dynamic demo system and off-topic restrictions |
| `4a5b35c` | Adjusted token size for optimized prompt context |

---

## 🧪 Testing Summary

- Verified backend endpoints through Postman  
- Checked end-to-end RAG flow with sample sitemap inputs  
- Confirmed STT feature works in Chrome and Edge browsers  
- Integrated and tested chatbot UI with backend API  
- Validated BM25 + Azure Embeddings hybrid ranking effectiveness  

---

## 📦 Setup Instructions

1. **Clone the repository**
   ```bash
   git clone https://github.com/cazelabs-solutions/AI_website_chatbot.git
   cd AI_website_chatbot
````

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Run the backend**

   ```bash
   python app.py
   ```

4. **Open the frontend**

   * Launch `index.html` in your browser
   * Enter website URL or query to start interaction

---

## 🧾 License

This project is maintained by **Caze Labs Solutions** and distributed for internal AI experimentation and educational use.


