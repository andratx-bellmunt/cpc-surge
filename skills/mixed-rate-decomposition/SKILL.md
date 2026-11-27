---
name: mixed-rate-decomposition
description: Perform mixed-rate (mix-shift vs. rate-change) decomposition on any advertising or business ratio metric (such as CPC, CPA, CPM, CTR, CVR, ROAS, or AOV) across two differentiated time periods. Use when analyzing blended metric changes across segments (campaigns, channels, geos, devices, match types) to separate true within-segment performance shifts from volume-mix effects and Simpson's paradox.
---

# Mixed-Rate Decomposition for Ratio Metrics

## Overview
Blended ratio metrics frequently move because volume shifts between low-rate and high-rate segments rather than because underlying segment efficiency changed (Simpson's paradox). This skill decomposes the total change in any ratio metric $R = \frac{N}{D}$ between a **Baseline Period ($A$)** and a **Comparison Period ($B$)** into:

1. **Rate Effect (Within-Segment Performance):** Change driven by segment-level ratios shifting while holding volume weights at Period $A$ levels.
2. **Mix Effect (Volume Allocation Shift):** Change driven by denominator volume shifting across segments while holding segment ratios at Period $A$ levels.
3. **Interaction Effect (Joint Shift):** Combined effect of simultaneous mix and rate changes across segments.

---

## Step 1: Identify Schema, Metric & Period Mapping
Inspect the user's dataset (CSV, table, SQL output, or pasted rows) and confirm the following mappings before calculating:

* **Segment Dimension(s):** The grouping column(s) (e.g., `campaign`, `channel`, `device`, `country`, `ad_group`). If multiple hierarchy levels exist, start with the primary business breakdown unless asked for multi-level decomposition.
* **Period Column & Values:** Identify **Period $A$ (Baseline)** and **Period $B$ (Comparison)**.
* **Numerator ($N$) & Denominator ($D$):** Map raw additive volume columns—never average pre-computed ratios.
  * **CPC:** $N = \text{Cost}$, $D = \text{Clicks}$
  * **CPA:** $N = \text{Cost}$, $D = \text{Conversions}$
  * **CPM:** $N = \text{Cost} \times 1000$, $D = \text{Impressions}$
  * **CTR:** $N = \text{Clicks}$, $D = \text{Impressions}$
  * **CVR:** $N = \text{Conversions}$, $D = \text{Clicks}$
  * **ROAS / MER:** $N = \text{Revenue}$, $D = \text{Cost}$
  * **AOV:** $N = \text{Revenue}$, $D = \text{Orders}$
* **Polarity:** Confirm whether an increase in $R$ is unfavorable (e.g., CPC, CPA, CPM) or favorable (e.g., CTR, CVR, ROAS, AOV).

If any mapping is ambiguous, ask one concise clarifying question before running the analysis.

---

## Step 2: Data Hygiene & Edge-Case Handling
Before computing effects, validate and clean segment-level aggregates:

1. **Aggregate First:** Group raw rows by `(segment, period)` and sum $N$ and $D$ cleanly so each segment has at most one row in Period $A$ and one row in Period $B$.
2. **Zero Denominators ($D_{i,t} = 0$):**
   * If $D_{i,A} = 0$ and $D_{i,B} > 0$ (new segment in Period $B$), its segment rate $R_{i,A}$ is undefined. Treat its baseline reference rate as the Period $A$ portfolio blended rate $R_A$ (so its entry is captured cleanly in the **Mix Effect**: $(w_{i,B} - 0)(R_{i,B} - R_A)$ or flag new/churned segments explicitly in a dedicated reconciliation row so no undefined division occurs).
   * If $D_{i,A} > 0$ and $D_{i,B} = 0$ (paused/churned segment in Period $B$), weight $w_{i,B} = 0$; its exit contributes $-w_{i,A}(R_{i,A} - R_A)$ to the mix shift when centered around $R_A$.
   * **Standard Centered Convention (Recommended for New/Paused Segments):**
     Using $R_A$ as the reference benchmark ensures every segment—including new and paused segments—has a well-defined contribution that sums identically to $\Delta R$:
     * $\text{Rate}_i = w_{i,A}(R_{i,B} - R_{i,A})$ *(0 if $D_{i,A} = 0$ or $D_{i,B} = 0$)*
     * $\text{Mix}_i = (w_{i,B} - w_{i,A})(R_{i,A} - R_A)$ *(use $R_{i,B} - R_A$ if $D_{i,A} = 0$)*
     * $\text{Interaction}_i = (w_{i,B} - w_{i,A})(R_{i,B} - R_{i,A})$ *(0 if $D_{i,A} = 0$ or $D_{i,B} = 0$)*
   * Always verify that $\sum_i (\text{Rate}_i + \text{Mix}_i + \text{Interaction}_i) = R_B - R_A$ within floating-point tolerance ($< 10^{-9}$).
3. **Negative Values:** Flag negative spend, revenue, or clicks (e.g., refunds or data errors) and confirm whether to include them net or exclude them.

---

## Step 3: Run Deterministic Computation
Do not compute multi-segment decompositions mentally. Write and execute a short Python script (or SQL query if operating inside a database environment) to compute exact figures.

### Core Equations
For total portfolio volumes $N_t = \sum_i N_{i,t}$ and $D_t = \sum_i D_{i,t}$ in period $t \in \{A, B\}$:

* **Blended Ratios:**
  $$R_A = \frac{N_A}{D_A}, \qquad R_B = \frac{N_B}{D_B}, \qquad \Delta R = R_B - R_A$$
* **Segment Denominator Shares:**
  $$w_{i,A} = \frac{D_{i,A}}{D_A}, \qquad w_{i,B} = \frac{D_{i,B}}{D_B}$$
* **Segment Ratios (where $D_{i,t} > 0$):**
  $$R_{i,A} = \frac{N_{i,A}}{D_{i,A}}, \qquad R_{i,B} = \frac{N_{i,B}}{D_{i,B}}$$
* **Decomposition Components:**
  $$\text{Total Rate Effect} = \sum_i \text{Rate}_i$$
  $$\text{Total Mix Effect} = \sum_i \text{Mix}_i$$
  $$\text{Total Interaction Effect} = \sum_i \text{Interaction}_i$$
  $$\Delta R = \text{Total Rate Effect} + \text{Total Mix Effect} + \text{Total Interaction Effect}$$

*(Optional Symmetric / Kitagawa Option: If the user requests a two-way split with no separate interaction term, allocate $\frac{1}{2}\text{Interaction}_i$ equally to $\text{Rate}_i$ and $\text{Mix}_i$ and state that convention explicitly.)*

---

## Step 4: Structure the Output
Present the findings clearly for an advertising or business stakeholder:

### 1. Executive Headline
State the blended shift and the primary driver in 2–3 direct sentences:
* Period $A$ blended ratio vs. Period $B$ blended ratio (absolute change $\Delta R$ and relative % change).
* How much of $\Delta R$ came from **Mix Shift** vs. **True Rate Change** vs. **Interaction**.
* Whether Simpson's paradox occurred (e.g., blended ratio worsened even though most individual segments improved, or vice versa).

### 2. Decomposition Summary Table
| Component | Impact on $R$ | Share of $\Delta R$ | Interpretation |
| :--- | :--- | :--- | :--- |
| **Period $A$ Blended Ratio** | $R_A$ | — | Baseline benchmark |
| **Rate Effect** | $\pm \Delta R_{\text{rate}}$ | $X\%$ | Within-segment efficiency shift |
| **Mix Effect** | $\pm \Delta R_{\text{mix}}$ | $Y\%$ | Volume reallocation across segments |
| **Interaction Effect** | $\pm \Delta R_{\text{int}}$ | $Z\%$ | Combined mix & rate movement |
| **Period $B$ Blended Ratio** | $R_B$ | **100% of $\Delta R$** | Comparison period result |

### 3. Top Segment Drivers Table
Rank the top 5–10 segments by absolute total contribution $|\text{Rate}_i + \text{Mix}_i + \text{Interaction}_i|$ (not by raw rate delta alone, since tiny segments rarely move the blended metric):

| Segment | Share $A \to B$ | Rate $A \to B$ | Rate Effect | Mix Effect | Interaction | Total Impact |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Segment 1 | $w_{1,A} \to w_{1,B}$ | $R_{1,A} \to R_{1,B}$ | $\pm$ | $\pm$ | $\pm$ | $\pm$ |

### 4. Actionable Diagnostic Notes
Highlight concrete next steps grounded strictly in the numbers:
* **If Mix-Driven:** Identify which high-rate or low-rate segments gained/lost denominator share and ask whether that reallocation was intentional (e.g., scaling prospecting, expanding broad match, shifting geo budgets).
* **If Rate-Driven:** Isolate the top 2–3 segments driving within-segment degradation or improvement so optimization focuses where volume actually sits.
* **Denominator Context Note:** When analyzing metrics like ROAS or MER (where $D = \text{Spend}$), note explicitly that "mix shift" represents budget reallocation across segments, whereas for CPC/CVR ($D = \text{Clicks}$), "mix shift" reflects traffic volume distribution.