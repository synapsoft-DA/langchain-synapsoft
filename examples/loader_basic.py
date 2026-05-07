from __future__ import annotations

import os

from langchain_synapsoft import SynapDocuAnalyzerLoader


def main() -> None:
    loader = SynapDocuAnalyzerLoader(
        file_path="sample.pdf",
        base_url=os.environ["SYNAP_DA_BASE_URL"],
        api_key=os.environ["SYNAP_DA_API_KEY"],
        output_type="md",
        mode="page",
    )

    docs = loader.load()
    print(f"Loaded {len(docs)} document(s)")
    print(docs[0].metadata)
    print(docs[0].page_content[:300])


if __name__ == "__main__":
    main()
