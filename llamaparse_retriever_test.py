from llama_cloud_retriever import LlamaCloudRetriever

retriever = LlamaCloudRetriever()

results = retriever.retrieve(
    query="What are the recommendations for blunt aortic injury?",
    k=1
)

for result in results:
    for field, value in result.items():
        print(f"{field}: {value}")
    print("-" * 50)