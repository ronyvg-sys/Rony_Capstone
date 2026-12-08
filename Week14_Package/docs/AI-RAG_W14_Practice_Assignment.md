### Part 3 – Apply Failure Defenses to the Capstone

**Selected component: RAG Retrieval (`retrieve()` in `src/rag/naive_rag.py`)**

The selected component retrieves relevant project document chunks using OpenAI embeddings and cosine similarity. It is susceptible to transient failures, such as temporary OpenAI API rate limits or network issues; permanent failures caused by invalid inputs or index structures; silent failures where irrelevant chunks are retrieved; cascading failures caused by repeated external API timeouts; and adversarial risks from malicious instructions embedded in retrieved documents.

The appropriate defenses are retry with exponential backoff for transient failures, input validation and fast-fail for permanent errors, relevance checks for silent retrieval failures, and a circuit breaker for repeated external API failures. Retrieved document content should also be treated as untrusted input, with appropriate prompt boundaries and instructions to prevent malicious document content from influencing the assistant.

Write-operation permissioning and email confirmation are not required for this retrieval component because it performs read-only document retrieval and does not execute side-effecting operations.

These defenses are proposed improvements for the Capstone and are not all implemented in the current RAG code.