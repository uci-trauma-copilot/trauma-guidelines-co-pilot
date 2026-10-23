
from portkey_ai import Portkey
import os
from dotenv import load_dotenv

load_dotenv()

# from backend.src.trauma_copilot.retrieval.llama_cloud_retriever import LlamaCloudRetriever
from trauma_copilot.retrieval.llama_cloud_retriever import LlamaCloudRetriever

# Initialize portkey client
portkey_client = Portkey(api_key = os.environ.get("PORTKEY_API_KEY"))

retriever = LlamaCloudRetriever(portkey_client=portkey_client)

query = "What are the recommendations for blunt aortic injury?"

print("="*50)
print("="*20 + "(Basic Retrieve)" + "="*20)
print("="*50)

# Retrieve 1 result for the given query
results = retriever.retrieve(query=query, k=1)

# Print relevant fields for the results
print("="*50)
print("="*20 + "Results (Relevant Fields)" + "="*20)
print("="*50)

for i, result in enumerate(results):
    print("(Result" + str(i+1)+")")
    print("doc_title:" + str(result.get("doc_title")))
    print("page_number:" + str(result.get("page_number")))
    print("attachment info:" + str(result.get("attachments")))
    print("content:" + str(result.get("content")[0:300]))
    print("=========================================")

# Print all fields for the results
print("="*50)
print("="*20 + "Results (All Fields)" + "="*20)
print("="*50)

for i, result in enumerate(results):
    print("(Result" + str(i + 1) + ")")
    for field, value in result.items():
        if field == "content":
            print(f"{field}: {value[0:100]}")
            continue
        print(f"{field}: {value}")
    print("-" * 50)
    print("=========================================")

print("="*50)
print("="*20 + "(Retrieve with RRF)" + "="*20)
print("="*50)

alternate_queries, results = retriever.retrieve_with_rrf(query=query, k=5, num_queries=3)

# Print alternate queries
print("="*50)
print("="*20 + "Alternate Queries Generated" + "="*20)
print("="*50)

print("Original Query: "+query)

for n, alternate_query in enumerate(alternate_queries):
    print("Alternate Query " + str(n+1) + ": " + alternate_query)


# Print all fields for the results
print("="*50)
print("="*20 + "Results (All Fields)" + "="*20)
print("="*50)

for i, result in enumerate(results):
    print("(Result" + str(i + 1) + ")")
    for field, value in result.items():
        if field == "content":
            print(f"{field}: {value[0:100]}")
            continue
        print(f"{field}: {value}")
    print("-" * 50)
    print("=========================================")


# Now, grab the image bits associated with a result.
# The 'attachment_info' field of a result will look something like this:
# [
#   {
#       'attachment_name': 'screenshots/page_1.jpg',
#       'source_id': 'ba9629d0-562b-44bd-a898-0f6a94865a5d',
#       'type': 'screenshot'
#   },
#   {...},
#   ...
# ]

# First, grab the first attachment dict from the first result
attachment = results[0].get("attachments")[0]

# Then, grab the base64 inline data from get_image_data_url()
# Note, the image will reside in ram
image_bits = retriever.get_image_data_url(attachment)

# We can now pass the image bits directly to an LLM. Here is an example usage
response = portkey_client.chat.completions.create(
    model="@zotgpt-api-bedrock-mantle/google.gemma-4-26b-a4b",
    messages=[
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": "Describe this image.",
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": image_bits,
                    },
                },
            ],
        },
    ],
    max_tokens=512,
    temperature=0.0,
)

print(response.choices[0].message.content)


