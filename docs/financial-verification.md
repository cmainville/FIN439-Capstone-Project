# Independent financial verification — frozen IBM and original Portfolio D

**Executed 2026-12-02 by Codex/ChatGPT as an AI-assisted arithmetic check. Student review and acceptance recorded 2026-12-02.** The [standalone standard-library script](../scripts/verify_financials_independent.py) reads committed [IBM inputs](../model/inputs.json) and [six-security derived moments](../data/demo-derived-moments.json). It imports no production financial or portfolio function. Its [actual output](../output/financial-verification.json) preserves full precision, intermediate cash flows, the bridge and raw-series checks. Run `python3 scripts/verify_financials_independent.py > output/financial-verification.json` from the repository root. The optional `/tmp/fin439-alpha-six.csv` is private and is **not** submitted.

## IBM base DCF, September 1, 2026

All aggregate cash amounts below are USD millions. The independent script reconstructs H2 2026 and FY2027–2030 revenue, ex-financing EBIT, operating working capital, D&A, capex, capitalized software and operating FCFF from the committed inputs. The residual 2026 FCFF is H2 FCFF × 121/184. Explicit FCFF is discounted at midpoint dates from September 1 using `(1 + WACC)^years`. Terminal FCFF uses FY2030 operating EBIT × 1.025 × (1 − 16% NOPAT tax) × (1 − 2.5%/15% incremental ROIC).

| Cash-flow period | FCFF | Present value |
| --- | ---: | ---: |
| Sep–Dec 2026 residual | $4,791.142 | $4,736.749 |
| FY2027 | $11,596.170 | $10,956.797 |
| FY2028 | $12,916.997 | $11,396.679 |
| FY2029 | $13,094.122 | $10,790.018 |
| FY2030 | $13,514.090 | $10,400.677 |
| **Explicit total** | | **$48,280.919** |

WACC independently calculates to **7.07078194%**. FY2031 terminal EBIT is $15,085.348m, NOPAT $12,671.692m and FCFF $10,559.744m. Capitalizing at WACC minus 2.5% growth gives $231,027.069m terminal value; discounted to September 1, its present value is $171,815.187m. Operating enterprise value is **$220,096.107m**. The high terminal share makes the estimate sensitive to WACC, growth and terminal ROIC.

| Enterprise-to-equity bridge | USD millions |
| --- | ---: |
| Operating enterprise value | $220,096.107 |
| Add IBM Financing equity sidecar | +$1,450.000 |
| Add excess cash and securities ($9,280.525 estimated cash + $960 securities − $7,500 reserve) | +$2,740.525 |
| Less estimated corporate debt | −$48,940.000 |
| Less declared dividend payable | −$1,592.207 |
| Less noncontrolling interest | −$89.000 |
| **Common equity value** | **$173,665.425** |

Dividing by the **952.7m diluted-share proxy** gives **$182.287630/share**, or **$182.29 rounded**. Against the dated **$231.40** reference price, valuation upside is `182.287630 / 231.40 − 1 = −21.2240%` (**−21.22%**). Margin of safety uses a distinct denominator: `1 − 231.40 / 182.287630 = −26.9422%` (**−26.94%**). The minimum intrinsic value for an illustrative 20% margin of safety is `231.40 / (1 − 0.20) = $289.25/share`.

These independently computed values agree with [frozen reference output](../output/reference-case.md) at displayed precision. The small unrounded differences are rounding only. The student accepts the documented assumptions **for this historical illustrative analysis, subject to the stated data limitations**. This does not establish a current actionable valuation or approve an IBM investment.

## Portfolio D to hypothetical 5% IBM

Original weights are VTI 40%, VXUS 25%, XLE 15%, IWM 5%, IAU 15%, IBM 0%; proposed weights reduce VTI to 35% and add IBM at 5%. Both sum to 100%. Gross turnover `Σ|new − old|` is **10%**; one-way reallocation is 5%.

Annual arithmetic return is `wᵀμ` using annualized mean simple monthly returns. Annualized variance is `wᵀΣw` using the sample covariance matrix multiplied by 12; volatility is its square root. HHI is `Σw²`.

| Independently calculated metric | Original D | Proposed 5% IBM | Reference difference |
| --- | ---: | ---: | ---: |
| Annual arithmetic historical return | 13.7420122% | 14.1987288% | 0 at stored precision |
| Annualized historical volatility | 13.2744488% | 13.1567046% | <3×10⁻¹⁵ percentage points |
| HHI | 0.270 | 0.235 | floating-point roundoff only |
| Monthly maximum drawdown, private raw-series recomputation | −17.2196927% | −16.4669121% | 0 at stored precision |

The locally available private Alpha monthly adjusted-price CSV had **60 aligned closes / 59 simple monthly returns**, October 2021–September 2026. Its SHA-256 matched the committed source identity `12ee50be200665b06159589db2c9f0dc3df3e04710a0e4de121cbd0dca0ed16b`. Independent means and covariance differed from committed moments by at most **2.78×10⁻¹⁷** and **1.39×10⁻¹⁷**, respectively; a separate wealth/peak loop reproduced both drawdowns. Raw vendor prices remain private. If the CSV is unavailable on another machine, the script still verifies committed moments and reports raw-series verification unavailable. The six-security sample differs from the inherited earlier five-ETF Portfolio D sample (13.7434% return; 13.2729% volatility); this is a separate data window/source, not a correction of the inherited result.

Codex/ChatGPT wrote and ran these independent-from-production calculations; the student did **not** personally perform them. On 2026-12-02, the student reviewed and accepted the reproduced IBM DCF, portfolio calculations, margin-of-safety threshold and [cross-component contradiction](cross-component-test.md), and accepted the documented assumptions for historical illustrative analysis subject to the data limitations. The student expressly withheld approval of an IBM investment and authorization for live investment decisions. The original mandate, dated-data, AI-review and REVIEW HOLD gates remain unchanged.
