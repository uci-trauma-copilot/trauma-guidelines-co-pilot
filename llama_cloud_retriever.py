import base64
import os
from typing import Any

import httpx
from llama_cloud import LlamaCloud

from dotenv import load_dotenv
from portkey_ai import Portkey

load_dotenv()


class LlamaCloudRetriever:

    def __init__(self, index_id: str | None = None, portkey_client: Portkey | None = None,
                 expansion_model: str = "@zotgpt-api-bedrock-mantle/google.gemma-4-26b-a4b"):
        """
        This method initializes the LlamaCloudRetriever class

        :param index_id: LlamaParse cloud index id, otherwise from env variable
        """

        self.client = LlamaCloud(api_key=os.environ["LLAMA_CLOUD_API_KEY"])
        self.index_id = index_id or os.environ["LLAMA_CLOUD_INDEX_ID"]

        if not self.index_id:
            raise ValueError("Please set LLAMA_CLOUD_INDEX_ID.")

        self.expansion_model = expansion_model
        self.portkey_client = portkey_client

        self.file_id_mapping = self.get_file_id_mapping()

    def get_file_id_mapping(self):
        """
        This method gets the id-file mapping from LlamaParse for the index

        :return: dict of id-file mapping
        """

        file_id_mappings = {}

        results = self.client.retrieval.find(
            index_id=self.index_id,
        )

        for f in results.items:
            file_id_mappings[str(f.file_id)] = str(f.file_name)

        return file_id_mappings

    def retrieve(self, query: str, k: int = 5) -> list[dict]:
        """
        This method retrieves, from llamaparse, context chunks along with metadata.

        :param query: Query for which to retrieve data
        :param k: Int of context chunks to retrieve
        :return: list of dicts
        """

        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        if k < 1:
            raise ValueError("k must be at least 1.")

        response = self.client.retrieval.retrieve(
            index_id=self.index_id,
            query=query,
            top_k=k,
        )

        return self.extract_data(response.results)

    def extract_data(self, results: list[Any]) -> list[dict]:
        """
        This method extracts the relevant values from a list of context chunks, and returns them as a list of dicts

        :param results: Results passed in from LlamaParse retrieve() method
        :return: list of dicts
        """

        extracted = []

        for result in results:

            static = getattr(result, "static_fields", None)
            metadata = getattr(result, "metadata", None) or {}

            if hasattr(static, "model_dump"):
                static = static.model_dump()
            elif static is None:
                static = {}
            elif not isinstance(static, dict):
                static = vars(static)

            if hasattr(metadata, "model_dump"):
                metadata = metadata.model_dump()

            # Resolve source file ID and title.
            file_id = static.get("parsed_directory_file_id")

            title = self.file_id_mapping.get(file_id) #metadata.get("doc_title")

            # Convert screenshot attachment objects to dictionaries.
            attachments = static.get("attachments") or []
            normalized_attachments = []

            for attachment in attachments:
                if hasattr(attachment, "model_dump"):
                    attachment = attachment.model_dump()
                elif not isinstance(attachment, dict):
                    attachment = vars(attachment)

                normalized_attachments.append(attachment)

            extracted.append({
                # Retrieved content
                "content": getattr(result, "content", None),

                # Document identification
                "doc_title": title,
                "source_file_id": file_id,

                # Page and chunk information
                "page_number": static.get("page_range_start"),
                "page_range_start": static.get("page_range_start"),
                "page_range_end": static.get("page_range_end"),
                "chunk_index": static.get("chunk_index"),
                "chunk_start_char": static.get("chunk_start_char"),
                "chunk_end_char": static.get("chunk_end_char"),
                "chunk_token_count": static.get("chunk_token_count"),

                # Retrieval scores
                "score": getattr(result, "score", None),
                "rerank_score": getattr(result, "rerank_score", None),

                # Additional source information
                "metadata": metadata,
                "attachments": normalized_attachments,
            })

        return extracted

    def get_attachment_url(self, attachment: dict) -> str:
        """
        Method to grab the URL associated with an attachment

        :param attachment: attachment dict, must contain 'attachment_name' and 'source_id' keys
        :return: url, as str
        """

        response = httpx.get(
            "https://api.cloud.llamaindex.ai/api/v1/beta/attachments/"
            + attachment["attachment_name"],
            headers={
                "Authorization": (
                    f"Bearer {os.environ['LLAMA_CLOUD_API_KEY']}"
                )
            },
            params={"source_id": attachment["source_id"]},
            timeout=30,
        )
        response.raise_for_status()
        return response.json()["url"]

    def get_image_data_url(self, attachment: dict) -> str:
        """
        Method to grab image from url header of attachment. The image is stored in memory, as inline base64 data

        :param attachment: attachment dict, must contain 'attachment_name' and 'source_id' keys
        :return: image, as inline base64 data
        """

        url = self.get_attachment_url(attachment)

        image_response = httpx.get(url, timeout=60)
        image_response.raise_for_status()

        content_type = image_response.headers.get(
            "content-type", "image/jpeg"
        )
        image_base64 = base64.b64encode(
            image_response.content
        ).decode("utf-8")

        return f"data:{content_type};base64,{image_base64}"

    def expand_query(self, query: str, num_queries: int = 3) -> list[str]:
        """
        Generate alternative search queries while preserving the original.

        :param query: Original user query
        :param num_queries: Number of alternative queries to generate
        :return: Original query followed by alternatives
        """
        if not query or not query.strip():
            raise ValueError("Query cannot be empty.")

        if num_queries < 0:
            raise ValueError("num_queries cannot be negative.")

        query = query.strip()

        if num_queries == 0:
            return [query]

        response = self.portkey_client.chat.completions.create(
            model=self.expansion_model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You generate alternative search queries for retrieving "
                        "technical information from trauma practice guidelines. "
                        "Preserve the user's intent. Explore relevant synonyms, "
                        "technical terminology, and alternative phrasings. "
                        "Do not answer the question. Return only the alternative "
                        "queries, one per line, without numbering or commentary."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Original question: {query}\n"
                        f"Generate {num_queries} alternative search queries."
                    ),
                },
            ],
            temperature=0.0,
            max_tokens=300,
        )

        text = response.choices[0].message.content or ""

        alternatives = []
        seen = {query.casefold()}

        for line in text.splitlines():
            candidate = line.strip().lstrip("-*0123456789. ").strip()

            if candidate and candidate.casefold() not in seen:
                alternatives.append(candidate)
                seen.add(candidate.casefold())

            if len(alternatives) == num_queries:
                break

        return alternatives

    def reciprocal_rank_fusion(self, result_lists: list[list[dict]], rrf_k: int = 60) -> list[dict]:
        """
        Fuse ranked retrieval results using Reciprocal Rank Fusion.

        :param result_lists: One ranked list per query
        :param rrf_k: RRF smoothing constant
        :return: Deduplicated results sorted by RRF score
        """
        if rrf_k < 0:
            raise ValueError("rrf_k cannot be negative.")

        fused = {}

        for results in result_lists:
            for rank, result in enumerate(results, start=1):
                # Prefer stable chunk identifiers when available.
                content = result.get("content") or ""
                key = (
                    result.get("source_file_id"),
                    result.get("page_range_start"),
                    result.get("page_range_end"),
                    result.get("chunk_index"),
                )

                # Fall back to content when location metadata is missing.
                if all(value is None for value in key):
                    key = ("content", content.strip())

                if key not in fused:
                    fused[key] = {
                        **result,
                        "rrf_score": 0.0,
                        "matched_queries": 0,
                    }

                fused[key]["rrf_score"] += 1.0 / (rrf_k + rank)
                fused[key]["matched_queries"] += 1

        ranked = sorted(
            fused.values(),
            key=lambda item: item["rrf_score"],
            reverse=True,
        )

        for rank, result in enumerate(ranked, start=1):
            result["rrf_rank"] = rank

        return ranked

    def retrieve_with_rrf(self, query: str, k: int = 5, num_queries: int = 3, rrf_k: int = 60) -> list[dict]:
        """
        Expand the query, retrieve results for each query, and fuse them using RRF.

        :param query: Original user query
        :param k: Number of chunks to retrieve per query
        :param num_queries: Number of alternative queries to generate
        :param rrf_k: RRF smoothing constant
        :return: Ranked, deduplicated context chunks
        """
        if k < 1:
            raise ValueError("k must be at least 1.")

        queries = self.expand_query(query, num_queries=num_queries)

        result_lists = [
            self.retrieve(expanded_query, k=k)
            for expanded_query in queries
        ]

        return queries, self.reciprocal_rank_fusion(result_lists, rrf_k=rrf_k)
