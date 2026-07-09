# 📈 Cost-per-click surge attribution
Adapted from a real business scenario. A +18% cost-per-click surge is observed in aggregated data for 1,900+ digital advertising campaigns. Rate-mix decomposition is used to properly attribute the contribution of each individual campaign to the global figure.

## 🔗 Live Report
The full interactive data storytelling report—complete with narrative analysis and dynamic visualizations—is hosted live on my portfolio:
👉 **[View the Interactive Portfolio Report](https://andratx-bellmunt.github.io/portfolio/projects/cpcsurge.html)**


## 🛠️ Project Architecture

This repository is engineered using modular, industry-standard Python data pipelines. Heavy plotting logic and helper functions are isolated from the core narrative to keep code execution clean and readable.

```text
.
├── data/                  # Source CSV datasets
├── docs/                  # Clean production artifacts (rendered HTML)
├── src/
│   ├── notebooks/         # Narrative-driven analysis and modeling notebooks
│   └── utils/             # Modular Python utility scripts (e.g., plots.py)
├── templates/             # HTML injection fragments (analytics & tracking tokens)
├── _quarto.yml            # Automated Quarto build configurations
├── pyproject.toml         # Fast, reproducible dependency configurations (via uv)
└── uv.lock                # Deterministic lockfile for exact environment state
```


## 🚀 Quick Start & Reproducibility

This project utilizes `uv` for Python dependency management. Follow these steps to clone the repo and run the environment locally:

### Clone the Repository

```bash
git clone https://github.com/andratx-bellmunt/cpc-surge.git
cd cpc-surge
```

### Set Up the Environment

Ensure you have `uv` installed, then synchronize the environment (this will automatically create a virtual environment and install all pinned versions):
```bash
uv sync
```

### Explore the Code

To run the notebook with your active `uv` environment:

```bash
uv run jupyter notebook src/notebooks/nba.ipynb
```

## 📊 Methodology & Key Findings

* **The Problem & Actionable Insight:** The late-month CPC surge was caused by campaigns overspending to exhaust pre-assigned budgets. This analysis provides a prioritized list of exactly which campaigns to target first when restructuring budget limits and spending rates.
* **Methodological Choice over Shapley Values:** Shapley values were rejected primarily because they fail to capture the specific effects needed for this analysis. While their high computational complexity ($O(2^n)$) is an additional drawback, it could technically be bypassed using Monte Carlo sampling; however, Rate-Mix Decomposition was chosen because it delivers exact, deterministic results in linear time ($O(n)$) without the random fluctuations introduced by sampling.
* **Ranking Stability:** To ensure the top-100 campaign ranking isn't just a result of short-term random fluctuations, bootstrap resampling can be used to calculate an inclusion frequency, ensuring stakeholders prioritize robust targets.
* **Current Limitations & Future Scope:** For simplicity, all clicks were treated equally here, though real-world application requires segmenting by country/product. Additionally, while this notebook focuses on client costs (CPC), the same rate-mix framework can be extended in the future to track revenue-based ratios like RPC and ROI.


## 📜 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.