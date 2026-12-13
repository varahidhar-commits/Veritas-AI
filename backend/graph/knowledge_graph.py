import re
from collections import Counter
import networkx as nx
from pyvis.network import Network

from backend.ingestion.pdf_loader import ROOT
from backend.ingestion.multi_loader import load_multiple_pdfs


class KnowledgeGraph:

    def __init__(self):

        self.graph = nx.Graph()

        self.stopwords = {
            "the", "and", "this", "that", "with",
            "from", "have", "will", "which", "their",
            "there", "about", "into", "your", "what",
            "when", "where", "these", "those", "been",
            "were", "they", "also", "more", "than"
        }

    def extract_keywords(self, text):

        words = re.findall(r"[a-zA-Z]{4,}", text.lower())

        filtered = [
            word for word in words
            if word not in self.stopwords
        ]

        return Counter(filtered).most_common(8)

    def build(self, pages):

        documents = {}

        for page in pages:

            source = page["source"]

            documents.setdefault(source, [])
            documents[source].append(page["text"])

        for source, texts in documents.items():

            document_id = f"doc:{source}"

            self.graph.add_node(
                document_id,
                label=source,
                color="#38BDF8",
                size=35
            )

            keywords = self.extract_keywords(
                " ".join(texts)
            )

            for keyword, frequency in keywords:

                keyword_id = f"keyword:{keyword}"

                self.graph.add_node(
                    keyword_id,
                    label=keyword,
                    color="#34D399",
                    size=20
                )

                self.graph.add_edge(
                    document_id,
                    keyword_id,
                    value=frequency,
                    title=f"Occurrences: {frequency}"
                )

        return self.graph

    def visualize(self):

        network = Network(
            height="800px",
            width="100%",
            bgcolor="#0F172A",
            font_color="white",
            cdn_resources="in_line"
        )

        network.from_nx(self.graph)

        network.barnes_hut()

        output = ROOT / "knowledge_graph.html"

        html_content = network.generate_html(
            notebook=False
        )

        with open(output, "w", encoding="utf-8") as file:
            file.write(html_content)
        print("Knowledge Graph Created!")
        print("Total Nodes:", self.graph.number_of_nodes())
        print("Total Edges:", self.graph.number_of_edges())
        print("Saved:", output)


if __name__ == "__main__":

    pages = load_multiple_pdfs(ROOT / "data")

    if not pages:
        raise SystemExit("No documents found.")

    graph = KnowledgeGraph()

    graph.build(pages)

    graph.visualize()
