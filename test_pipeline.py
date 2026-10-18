import os
from dotenv import load_dotenv
from portkey_ai import Portkey
from llama_cloud_retriever import LlamaCloudRetriever

# 1. Load keys from .env
load_dotenv()

# 2. Initialize the LlamaCloud Retriever (Jared's script)
retriever = LlamaCloudRetriever()

# 3. Initialize Gemini via the Portkey Gateway
portkey_client = Portkey(
    api_key=os.environ.get("PORTKEY_API_KEY"),
    provider="google",
    Authorization=f"Bearer {os.environ.get('GOOGLE_API_KEY')}"
)

def test_query_pipeline(user_question: str):
    print(f"\n--- Question: {user_question} ---")
    print("1. Retrieving chunks from LlamaCloud...")
    
    # Retrieve the top 5 chunks
    retrieved_data = retriever.retrieve(query=user_question, k=5)
    context_text = "\n\n".join([chunk.get("content", "") for chunk in retrieved_data if chunk.get("content")])
    
    print("2. Generating answer via Gemini 3.8 Flash...")
    
    # Apply strict fallback prompt
    system_message = (
        "You are a medical AI assistant providing answers based strictly on the provided Eastern Association for the Surgery of Trauma (EAST) guidelines.\n"
        "If the answer is not contained within the context, you must explicitly state: 'No applicable recommendation was identified in the EAST guidelines.'\n\n"
        f"Context:\n{context_text}"
    )
    
    # Generate the answer
    response = portkey_client.chat.completions.create(
        model="gemini-3.8-flash",
        messages=[
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_question}
        ]
    )
    
    print("\n--- FINAL ANSWER ---")
    print(response.choices[0].message.content)
    
    print("\n--- CITATIONS ---")
    for doc in retrieved_data:
        title = doc.get("doc_title", "Unknown")
        page = doc.get("page_number", "Unknown")
        print(f"File: {title} | Page: {page}")

# Run a test question
if __name__ == "__main__":
    test_query_pipeline("What is the protocol for VTE prophylaxis?")