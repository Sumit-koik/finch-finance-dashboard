
#  Finch – AI-Powered Financial Advisor & Expense Manager

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-412991?style=for-the-badge&logo=openai&logoColor=white)
![LangChain](https://img.shields.io/badge/LangChain-121212?style=for-the-badge)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![Render](https://img.shields.io/badge/Render-000000?style=for-the-badge&logo=render&logoColor=white)

##  Overview

**Finch** is an AI-powered personal finance management platform designed to simplify expense tracking, financial analysis, and intelligent financial assistance.

The application integrates Artificial Intelligence, Large Language Models (LLMs), Optical Character Recognition (OCR), and data analytics to help users understand their financial activities and make informed financial decisions through an interactive dashboard.

This project was developed as part of the **Agentic AI Internship Program at Capable India**.

---

##  Problem Statement

Managing personal finances manually can be time-consuming, inefficient, and prone to errors. Traditional expense management systems often lack intelligent financial insights, automated data extraction, and personalized assistance.

Finch addresses these challenges by combining financial management, OCR-based automation, AI assistance, and interactive data visualization within a unified platform.

---

##  Key Features

- Interactive Financial Dashboard** – View financial activities through interactive charts and visualizations.
- Expense Management** – Record, monitor, and analyze expenses.
- OCR-Based Payment Scanning** – Extract financial information from payment screenshots and receipts.
- AI Financial Assistant** – Generate financial insights and assistance using LLM integration.
- Income Management** – Monitor income and financial transactions.
- Cash Flow Analysis** – Analyze income, expenses, and financial balance.
- Monthly Financial Reports** – Review monthly financial performance.
- Data Visualization** – Understand financial trends through interactive charts.
- Sample Data Support** – Explore application functionality using demonstration data.
- Cloud Deployment** – Access the application through a web browser.

---

##  Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Core programming language |
| Streamlit | Frontend and interactive dashboard |
| LangChain | LLM integration framework |
| OpenAI | AI-powered financial assistance |
| Tesseract OCR | Text extraction from images |
| Pandas | Data processing and financial analysis |
| Altair | Interactive data visualization |
| Pillow | Image processing |
| PyPDF | PDF document processing |
| Requests | API communication |
| Git & GitHub | Version control |
| Render | Cloud deployment |

---

##  System Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit Dashboard]
    B --> C[Application Logic]
    C --> D[OCR Module]
    C --> E[Financial Management Module]
    C --> F[AI Financial Assistant]
    D --> G[Text and Data Extraction]
    E --> H[Financial Data Processing]
    F --> I[LangChain and LLM Integration]
    G --> J[Financial Analytics]
    H --> J
    I --> K[Financial Insights]
    J --> L[Reports and Visualizations]
    K --> M[Interactive Dashboard]
    L --> M
```

---

##  Application Workflow

1. The user accesses the Finch financial dashboard.
2. The user enters financial information or uploads a payment screenshot.
3. Tesseract OCR extracts text from uploaded images.
4. The extracted information is processed by the application.
5. Financial data is analyzed using Python and Pandas.
6. The AI assistant uses LLM integration to support financial insights.
7. Interactive charts display financial trends and spending patterns.
8. Monthly reports and financial summaries are presented to the user.

---

##  Core Modules

### 1. Financial Management Module

- Income and expense management
- Financial transaction processing
- Financial summaries
- Spending analysis

### 2. OCR Module

- Payment screenshot processing
- Image-based text extraction
- Financial information extraction
- Reduction of manual data entry

### 3. AI Financial Assistant

- Natural language interaction
- LLM-based financial assistance
- Financial insights generation
- Financial decision-making support

### 4. Cash Flow Analysis Module

- Income and expense comparison
- Cash flow monitoring
- Financial balance analysis

### 5. Reporting and Visualization Module

- Monthly financial reports
- Interactive charts
- Financial trend analysis
- Dashboard-based visualization

---

##  Project Structure

```text
finch-finance-dashboard/
│
├── .streamlit/
├── Finch-Deploy/
├── app.py
├── cashflow.py
├── finance.py
├── monthly_report.py
├── payment_ocr.py
├── payment_ui.py
├── config.toml
├── requirements.txt
├── packages.txt
├── .gitignore
└── README.md
```

---

##  Installation and Setup

### Prerequisites

- Python
- Git
- Tesseract OCR
- OpenAI API credentials for AI functionality

### Step 1: Clone the Repository

```bash
git clone https://github.com/Sumit-koik/finch-finance-dashboard.git
```

### Step 2: Navigate to the Project Directory

```bash
cd finch-finance-dashboard
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate the Virtual Environment

**Windows**

```bash
venv\Scripts\activate
```

**Linux / macOS**

```bash
source venv/bin/activate
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Configure the Application

- Install Tesseract OCR on your system.
- Configure the required API credentials.
- Store API keys securely using environment variables or application secrets.
- Never commit API keys to the public repository.

### Step 7: Run the Application

```bash
streamlit run app.py
```

Open the following URL in your browser:

```text
http://localhost:8501
```

---

##  Deployment

The application is deployed using the **Render Cloud Platform**, enabling users to access the financial dashboard through a web browser without requiring local installation.

---

##  Data Privacy and Security

Financial information requires careful handling. The following security practices are recommended when configuring and using Finch:

- Secure API key management.
- Protection of sensitive financial information.
- Validation of user inputs and uploaded documents.
- Avoidance of sensitive information in public repositories.
- Use of sample or anonymized data for demonstrations.

---

##  Learning Outcomes

Through the development of this project, I gained practical experience in:

- Agentic AI concepts and workflows
- Large Language Model integration
- Prompt engineering
- Optical Character Recognition
- Python application development
- Financial data processing and analysis
- Interactive dashboard development
- API integration
- Git and GitHub version control
- Cloud application deployment
- Software debugging and problem-solving

---

##  Future Enhancements

- Retrieval-Augmented Generation (RAG) integration
- Advanced multi-agent architecture
- Secure user authentication and authorization
- Database integration for persistent financial records
- Machine learning-based expense prediction
- Automated budget alerts and notifications
- Personalized financial recommendations
- Mobile application integration
- Advanced financial data security
- Multilingual support

---

##  Internship Details

| Parameter | Details |
|-----------|---------|
| Organization | Capable India |
| Role | Agentic AI Project Intern |
| Project | Financial Advisor & Expense Manager AI Agent |
| Domain | Artificial Intelligence and Financial Technology |
| Development Language | Python |
| Deployment Platform | Render |

---

##  Author

### Sumit Kiran Koik

**Computer Science and Engineering**

Walchand Institute of Technology, Solapur

**Interests:** Software Development, Artificial Intelligence, Agentic AI, Backend Development and Data Analytics.

[![GitHub](https://img.shields.io/badge/GitHub-Sumit--koik-181717?style=for-the-badge&logo=github)](https://github.com/Sumit-koik)

---

##  Acknowledgements

- Capable India
- Agentic AI Internship Mentors
- OpenAI
- LangChain
- Streamlit
- Tesseract OCR
- Open-source developer community

---

##  Disclaimer

Finch is developed for educational, research, and personal finance management purposes. AI-generated financial insights should not be considered a substitute for professional financial advice.

---

<div align="center">

### If you find this project useful, consider giving it a star!

**Developed by Sumit Koik**

</div>
