from __future__ import annotations

import os

from langchain_synapsoft import SynapDocuAnalyzerTool


def main() -> None:
    tool = SynapDocuAnalyzerTool(
        base_url=os.environ["SYNAP_DA_BASE_URL"],
        api_key=os.environ["SYNAP_DA_API_KEY"],
    )

    content = tool.invoke({"file_path": "sample.pdf", "output_type": "md"})
    print(content[:300])


if __name__ == "__main__":
    main()
