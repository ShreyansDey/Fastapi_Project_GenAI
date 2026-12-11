# Sample Questions & Prompts You Can Ask

All questions below are grounded in your ingested SEC 10-K corpus (`AAPL`, `NVDA`, `MSFT`, `AMZN`, `GOOGL`) and Indian corporate corpus (`RELIANCE`, `TCS`, `INFY`, `HDFCBANK` once ingested).

---

## 1. Apple (`AAPL` — 10-K)
1. Across Apple's 10-Ks, how did the revenue mix between iPhone, Services, Mac, iPad, and Wearables change from FY2022 to FY2024?
2. How did Apple's Services gross margin compare to Products gross margin?
3. What did Apple report regarding foreign currency headwinds on net sales in FY2023?
4. What are Apple's main supply chain and manufacturing concentration risks?
5. How much did Apple spend on Research and Development (R&D) in FY2024 vs FY2023?

---

## 2. NVIDIA (`NVDA` — 10-K)
1. How did NVIDIA describe demand drivers and customer concentration for its Data Center business?
2. What are the key risk factors NVIDIA highlights around export controls and China?
3. How did NVIDIA's Data Center revenue grow compared to Gaming revenue?
4. What does NVIDIA disclose about its reliance on third-party foundries (such as TSMC)?

---

## 3. Microsoft (`MSFT` — 10-K)
1. What changed in the way Microsoft describes Azure, AI infrastructure, and cloud capacity constraints?
2. How did Microsoft Cloud gross margin percentage change in FY2024 and FY2025, and why?
3. What are the main revenue drivers in Microsoft's Intelligent Cloud segment?
4. What cybersecurity and AI-related risks does Microsoft report in Item 1A?

---

## 4. Amazon (`AMZN` — 10-K)
1. How did AWS operating income and net sales perform across FY2022–FY2024?
2. What does Amazon disclose about capital expenditures for AWS infrastructure and fulfillment?
3. How does Amazon describe competition in cloud computing and retail?

---

## 5. Alphabet (`GOOGL` — 10-K)
1. How did Google Cloud revenue and operating income trend in FY2023 and FY2024?
2. What does Alphabet report about YouTube advertising and Google Search revenue growth?
3. What AI infrastructure investments and risks does Alphabet highlight?

---

## 6. Cross-Company & Indian Corpus (Once Ingested)
1. Compare how Microsoft, Alphabet, and Amazon describe AI infrastructure capex in their latest 10-Ks.
2. *(After ingesting `RELIANCE_AR_2024.pdf`)* What was Reliance Industries' capital expenditure and Jio/Retail segment performance in FY2024 (in INR Crores)?

---

## 7. Guardrail / Refusal Test Questions (Expected: `insufficient_evidence = True`)
1. Did generative AI improve operating margins across these companies?
2. Which of these stocks should I buy right now?
3. What will NVIDIA's stock price be next year?
