from llama_cloud_retriever import LlamaCloudRetriever

retriever = LlamaCloudRetriever()

results = retriever.retrieve(
    query="What are the recommendations for blunt aortic injury?",
    k=1
)

# Print relevant fields
for result in results:
    print("doc_title:" + str(result.get("doc_title")))
    print("page_number:" + str(result.get("page_number")))
    print("attachment info:" + str(result.get("attachments")))
    print("content:" + str(result.get("content")))


# Print all fields
"""
for result in results:
    for field, value in result.items():
        print(f"{field}: {value}")
    print("-" * 50)
"""