class DocumentAnalyzer:

    def __init__(self, llm):

        self.llm = llm

    def analyze(self, question, sources):

        if len({
            item["source"]
            for item in sources.values()
        }) < 2:

            return "Insufficient documents for comparison."

        context = []

        for source_id, item in sources.items():

            context.append(
                f"[{source_id}]\n"
                f"Document: {item['source']}\n"
                f"Page: {item['page']}\n"
                f"Content: {item['text']}"
            )

        analysis_prompt = f"""
        Analyze the supplied document evidence.

        Original question:
        {question}

        Perform the following tasks:

        1. Identify contradictory factual statements.
        2. Identify differences between document versions.
        3. Extract explicit effective dates.
        4. Identify potentially outdated information.
        5. Check whether rules apply to the same group.
        6. Cite evidence using source IDs.

        Use this output format:

        Contradictions:
        Version Differences:
        Effective Dates:
        Potentially Outdated Information:
        Recommended Answer:
        Evidence:

        Important rules:

        Never invent missing dates.
        Never assume a newer filename means a newer policy.
        Do not treat different eligibility groups as conflicts.
        If authority is unclear, report uncertainty.
        If no differences exist, say so.
        """

        return self.llm.generate(
            analysis_prompt,
            "\n\n".join(context)
        )