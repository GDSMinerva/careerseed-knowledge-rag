# Job Title Prediction: RAG Implementation & Testing Plan

## Overview
Currently, the system uses a Large Language Model (Gemini) to predict a job title based on a user's free-text job description. This approach is proving unreliable because the LLM often generates highly specific, verbose titles (e.g., `"Junior/Mid-level Full Stack Java Developer (Application-focused)"`). 

When these overly specific titles are passed to the `cv-job-matcher` microservice, the LinkedIn search scraper receives 0 results because job platforms rely on standard, generalized taxonomy (e.g., `"Java Developer"`).

To address this, we are planning to implement a **Retrieval-Augmented Generation (RAG)** system built on a standardized taxonomy of recognized job titles.

---

## Manual Testing & Issue Tracking
*Use this section to document specific failures encountered during manual testing of the current LLM implementation.*

### Issue 1: Overly Specific Output Breaks Scrapers
* **Behavior Observed:** The user pasted a complex job description. The LLM predicted `"Junior/Mid-level Full Stack Java Developer (Application-focused)"`.
* **Why it happens:** The LLM is summarizing the text perfectly, but it does not know that search platforms like LinkedIn require generalized taxonomy.
* **How RAG fixes it:** Instead of generating a new title from scratch, the system will embed the user's description and retrieve the closest standard title from our vector database (e.g., retrieving `"Backend Developer"` or `"Java Engineer"`).

### Issue 2: Semantic Misunderstanding Leads to Low Matching Scores
* **Behavior Observed:** When analyzing a CV for a "Full Stack Java Developer", the system failed to recognize the alignment between the candidate's skills (Java, Spring Boot, Angular) and the target job title, resulting in an artificially low matching score (-90) and entirely irrelevant course/project recommendations.
* **Why it happens:** The current AI implementation struggles with contextual mapping and semantic understanding of job titles. It relies too heavily on static keyword matching without a clear, normalized taxonomy of the skills that actually define the job title. Consequently, it falsely flags core skills as "missing".
* **How RAG fixes it:** By introducing a RAG system, "Full Stack Java Developer" can be query-embedded to retrieve its typical "Canonical Skillset" (e.g., Spring Boot, Angular, Architecture, REST APIs) from a vector database. RAG ensures the model evaluates the CV against semantically enriched and contextually correct skill expectations, accurately calculating gaps and generating highly relevant recommendations instead of guessing from scratch.

### Issue 3: Technical Assessment (QCM) Predictability and Low Difficulty
* **Behavior Observed:** In multiple-choice questions (MCQs), the longest answer choices (often B or C) are frequently selected as the "correct" ones by default. Questions are generally predictable and lack genuine difficulty.
* **Why it happens:** The foundational LLM relies on common training patterns wherein verbosity implies correctness or nuance. Without a curated constraint of grounded knowledge, the model defaults to structural patterns (like writing one extremely detailed option and several short "dummy" options) rather than relying on deep, specialized reasoning to craft equally plausible distractors. 
* **How RAG fixes it:** By utilizing RAG to fetch content from a curated corpus of difficult technical questions, official documentation, and best practices, we ground the LLM in "hard truths" before generation. The generation prompt can compel the LLM to structure distractors using the retrieved contextual knowledge so that all options maintain identical length, style, and plausibility, enforcing deep understanding rather than pattern recognition.

### Issue 4: Chatbot Understanding and Contextual Awareness Is Weak
* **Behavior Observed:** The chatbot occasionally provides incomplete/incorrect responses, lacks contextual awareness regarding the user's specific state within the application, and fails to give accurate user guidance in multi-turn conversations.
* **Why it happens:** The chatbot generates responses based purely on standard base-model knowledge and basic system prompts. It operates without live access to the application's actual logic, state, dynamic documentation, or internal platform rules.
* **How RAG fixes it:** Integrating RAG equips the chatbot with an operational memory. Whenever the user queries the chatbot, it can retrieve up-to-date application documentation, user FAQs, system states, and navigation workflows stored in a vector database. The chatbot will "read" how a platform feature actually works before replying, guaranteeing accurate guidance, strong multi-turn coherence, and deep contextual awareness.

### Issue 5: Course & Project Hallucination in Fallback Mode
* **Behavior Observed:** When the Python SBERT service is unavailable, the system falls back to LLM-generated courses (in `LearningPathService.cs`). These recommendations often include broken URLs, non-existent course titles, or generic project ideas that don't match the specific industry requirements.
* **Why it happens:** The LLM is asked to provide "real course titles" and "direct URLs" from its internal training data. Since LLMs are not real-time browsers, they hallucinate plausible-looking but non-functional links based on patterns.
* **How RAG fixes it:** RAG eliminates hallucination by grounding the generation in a verified catalog of ~10,000+ real courses and project templates. Instead of inventing data, the system retrieves the top matches from a vector database (ChromaDB), ensuring every link and title provided to the user is 100% genuine and accessible.

### Issue 6: Shallow and Generic Dashboard Insights
* **Behavior Observed:** The AI-generated dashboard insights (in `DashboardService.cs`) often produce generic motivational filler like "Keep up the good work!" or "Stay focused," which adds little value to the user's career journey.
* **Why it happens:** The prompt for dashboard insights is limited to simple numerical counts (courses enrolled, jobs saved). It lacks access to the granular details of the user's specific technical weaknesses or the high-level requirements of their target roles.
* **How RAG fixes it:** By retrieving the user's specific "Missing Skills" and "Weaknesses" from the vector store and cross-referencing them with current market trends retrieved via RAG, the dashboard can provide hyper-personalized advice (e.g., "You are only 2 projects away from matching 95% of 'Full Stack Java' roles in your area—start the Kubernetes deployment project today.").

### Issue 7: Arbitrary Harshness in CV Scoring
* **Behavior Observed:** The `CVAnalysisService.cs` prompt forces an "EXTREMELY STRICT" and "harsh" persona, which can lead to discouragingly low scores and inconsistent grading across different CVs.
* **Why it happens:** Without a grounding benchmark, the LLM subjectively interprets what "Senior" or "80%" means based on a text prompt. This leads to high variance and "AI moodiness" where the same profile might get wildly different scores.
* **How RAG fixes it:** RAG provides objective "Industry Standard Benchmarks" retrieved from a database of successful role-profiles. The LLM then performs a factual comparison against these retrieved benchmarks rather than relying on a subjective "harsh recruiter" persona, leading to more accurate, consistent, and useful scoring.

---

## Future RAG Architecture Proposal

Once manual testing is complete, the proposed design will look roughly like this:

1. **The Taxonomy Layer**: We will compile a dataset of ~1,000 to ~5,000 standard job titles (e.g., LinkedIn/O*NET standardized taxonomies).
2. **Embedding & Storage**: These standard titles will be converted to vectors and stored in our local ChromaDB.
3. **Retrieval**: When a user pastes a job description, we will embed the text and query ChromaDB for the Top-5 closest standard job titles.
4. **Augmented Prompting (Optional)**: We feed the original description + the Top-5 retrieved standard titles into the LLM, instructing it: *"Pick the most appropriate title from this provided list."*

This guarantees the output will **always** be a highly searchable, standardized title, ensuring the LinkedIn Web Scraper successfully finds job cards.

---

## ⚖️ Optimization Validation: Is RAG Enough?

While implementing RAG addresses the "Knowledge & Context" deficit, it is **not alone sufficient** to fully optimize the application. To achieve production-grade quality, we must extend our strategy into three additional pillars:

### 1. Accuracy vs. Hallucination (The RAG Win)
* **Validation:** RAG is the single most effective tool for fixing the `-90` score error and broken course links. By grounding the LLM in a "Source of Truth," we eliminate the primary cause of inaccuracy: the LLM's tendency to guess when context is missing.
* **Extension:** We should also implement **Source Attribution**. The UI should show *why* a course was recommended (e.g., "Retrieved from Coursera Index based on your Java gap"), increasing user trust.

### 2. Overall Quality (The Personalization Pillar)
* **Validation:** RAG improves quality by moving from "generic" to "specific." However, "Quality" also depends on the **Logic of the Prompt** itself. 
* **Extension:** We must implement **Agentic Workflows**. Instead of a single prompt, we use a chain (e.g., Step 1: Normalize Title -> Step 2: Retrieve Skills -> Step 3: Compare CV). This modularity allows for much finer control over quality than a "one-shot" RAG prompt.

### 3. Application Performance (The Latency Challenge)
* **Validation:** RAG actually **decreases raw speed** because it adds a vector search step before the LLM generates a response. To users, this feels slower.
* **Extension:** To optimize *performance*, we must implement:
    *   **Semantic Caching:** If a user searches for "Java dev" and another for "Java developer," we serve the cached RAG result instead of re-querying.
    *   **Hybrid Search:** Pure vector search can sometimes miss exact keywords (like "JDK 21"). Combining BM25 (keyword) + Vector (semantic) ensures the highest precision.

### ✅ Final Summary
Resolving the 7 identified issues via RAG will solve **~80% of the accuracy and contextual failures.** To reach 100% optimization, the roadmap must eventually include **automated evaluation (LLM-as-a-judge)** to prove these changes are working and **latency caching** to ensure the app remains fast and responsive. 

**Conclusion:** RAG is the necessary foundation, but "System Design" (caching, eval, agents) is the roof that completes the house.
