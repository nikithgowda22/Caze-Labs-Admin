# 🧠 CazeLabs Website Chatbot

The **CazeLabs Website Chatbot** is an intelligent, web-based assistant designed to provide **context-aware responses** directly on the **Caze Labs** website. It leverages **Retrieval-Augmented Generation (RAG)** to understand user intent, retrieve the most relevant information from website content, and generate precise, human-like answers.

---

## 🚀 Key Features

* **Automated Website Content Understanding**
  Crawls and indexes all relevant pages from the Caze Labs sitemap for intelligent query responses.

* **Hybrid Retrieval System (RAG)**
  Combines **semantic embeddings (Azure)** and **BM25 re-ranking** to deliver accurate and relevant answers.

* **Seamless Frontend Integration**
  Built with **HTML, CSS, and JavaScript**, making it easily embeddable into any section of the Caze Labs website.

* **Voice Interaction Support**
  Includes a **Speech-to-Text (STT)** feature that allows users to ask questions via voice.

* **Dynamic Response Optimization**
  Adapts its answers based on the conversation flow and website context.

---

## 🏗️ System Architecture

The chatbot follows a **Retrieval-Augmented Generation (RAG)** pipeline:

1. **Web Crawling (Crawl4AI)**

   * Extracts structured content from Caze Labs web pages using sitemap URLs.
2. **Data Processing & Embeddings**

   * Text is chunked and encoded using **Azure OpenAI Embeddings**.
3. **Hybrid Retrieval**

   * Uses **ChromaDB** for semantic vector search and **BM25** for keyword-based relevance.
4. **Contextual Response Generation**

   * The most relevant chunks are passed to the LLM to generate a final response.

---

## ⚡ Quick Start

1. **Clone the repository**

   ```bash
   git clone https://github.com/cazelabs-solutions/AI_website_chatbot.git
   cd AI_website_chatbot
   ```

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
   * Enter a query or start a conversation with the chatbot

---

## 🧾 License

This project is maintained by **Caze Labs Solutions** and is intended for **internal AI experimentation**, **website enhancement**, and **educational demonstration** purposes.
