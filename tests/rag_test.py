from src.rag.chunker import chunk_text
from src.rag.vectorstore import SimpleRAGRetriever
from src.rag.store import InMemoryStore
from src.rag.llm import generate_text

print("=== Testing RAG Module ===")

# 1. Test Chunker
print("\n[Chunker Test]")
text = "This is the first paragraph.\nThis is the second one with more details.\nAnother line here."
chunks = chunk_text(text, max_chars=50)
print("Chunks:", chunks)

# 2. Test Retriever
print("\n[Retriever Test]")
docs = [
    "Machine learning is a subset of artificial intelligence.",
    "Deep learning uses multiple layers for feature learning.",
    "NLP is about understanding human language."
]
retriever = SimpleRAGRetriever()
retriever.build(docs, chunk_size=50)
results = retriever.retrieve("What is NLP?", top_k=2, min_similarity=0.1)
print("Retriever Results:", results)

# 3. Test InMemoryStore
print("\n[InMemoryStore Test]")
store = InMemoryStore()
store.add_documents(docs)
store_results = store.query("Tell me about deep learning", top_k=2, min_similarity=0.1)
print("Store Results:", store_results)

# 4. Test LLM Fallback
print("\n[LLM Test]")
test_prompt = "Artificial intelligence is transforming industries."
output = generate_text(test_prompt, use_openai=False)  # forces fallback
print("LLM Output:", output)
