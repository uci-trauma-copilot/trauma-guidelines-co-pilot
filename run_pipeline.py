import os
import re
from dotenv import load_dotenv
from portkey_ai import Portkey
from llama_cloud_retriever import LlamaCloudRetriever

# 1. Load keys from .env
load_dotenv()

# 2. Initialize ZotGPT through Portkey FIRST
portkey_client = Portkey(api_key=os.environ.get("PORTKEY_API_KEY"))

# 3. Initialize the LlamaCloud Retriever with the client passed in
retriever = LlamaCloudRetriever(portkey_client=portkey_client)


def run_query_pipeline(user_question: str):
    print(f"\n--- Question: {user_question} ---")
    print("1. Retrieving chunks from LlamaCloud...")
    
    # Retrieve the top 5 chunks
    retrieved_data = retriever.retrieve(query=user_question, k=5)
    context_docs = [chunk for chunk in retrieved_data if chunk.get("content")]
    context_text = "\n\n".join(
        f'[{number}] {doc.get("doc_title", "Unknown")}, page {doc.get("page_number", "Unknown")}\n{doc["content"]}'
        for number, doc in enumerate(context_docs, start=1)
    )
    
    print("2. Generating answer via Gemma through ZotGPT...")
    
    # Apply strict fallback prompt
    system_message = (
        "You are a medical AI assistant providing answers based strictly on the provided Eastern Association for the Surgery of Trauma (EAST) guidelines.\n"
        "Cite the sources you use with their bracket numbers, such as [1].\n"
        "If the answer is not contained within the context, you must explicitly state: 'No applicable recommendation was identified in the EAST guidelines.'\n\n"
        f"Context:\n{context_text}"
    )
    
    # Generate the answer
    response = portkey_client.chat.completions.create(
        model="@zotgpt-api-bedrock-mantle/google.gemma-4-26b-a4b",
        messages=[
            {"role": "system", "content": system_message},
            {"role": "user", "content": user_question}
        ],
        temperature=0.0
    )
    
    answer_text = response.choices[0].message.content
    print("\n--- FINAL ANSWER ---")
    print(answer_text)
    
    print("\n--- CITATIONS ---")
    cited_numbers = {int(number) for number in re.findall(r"\[(\d+)\]", answer_text)}
    cited_docs = [
        (number, doc)
        for number, doc in enumerate(context_docs, start=1)
        if number in cited_numbers
    ]
    if not cited_docs:
        print("No sources cited.")
    for number, doc in cited_docs:
        title = doc.get("doc_title", "Unknown")
        page = doc.get("page_number", "Unknown")
        print(f"[{number}] File: {title} | Page: {page}")

# Run a test question
if __name__ == "__main__":
    run_query_pipeline("What is the protocol for VTE prophylaxis?")
