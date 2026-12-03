# Three video outlines — student recording plan

Every video must open with: “Codex assisted development and documentation; Purdue GenAI Studio generated the identified AI research. I own the financial analysis and decisions. This is educational, not investment advice.” Verify the exact exposed AI model and wording before recording. Webcam is required unless an approved accommodation applies; captions and corrected transcripts are pending.

## Video 1 — Research evolution and AI development (≤6:00)

1. Open with the disclosure. State the investment problem and how IBM/Portfolio D evolved into the integrated workbench.
2. Show an actual load-bearing Purdue research request, tool calls, source IDs, response and validation outcome.
3. Use the [student's Boeing AI-output challenge](ai-output-challenge.md): show the original question and finding screenshots; explain why existing VTI/VXUS/IBM portfolio drawdown cannot establish BA-specific risk, the student's subsequent **rejection** of that interpretation, and the corrected portfolio-level reading. The original application dispositions were pending, so describe the rejection as a later documented review. Point to Phase 03.6 commit `eef1732` and its scope-validation regression as the resulting system improvement. **[PENDING VIDEO RECORDING AND TIMESTAMP]**
4. Explain what the system cannot establish and why human review remains.

## Video 2 — Technical walkthrough (≤10:00)

1. Open with the disclosure. Launch from README and show Home → Demo.
2. Trace Research → SEC/market evidence → bounded AI → preliminary DCF → Simulation gates. Point to `workbench/research_agent.py::run_research_agent` and deterministic validation/finance code.
3. Show the [original Portfolio D → 5% IBM contradiction](cross-component-test.md): historical return, volatility, drawdown and HHI improve, while the [independent IBM DCF](financial-verification.md) is below the dated price and fails the 20% margin-of-safety gate. Show the [actual backend response](../output/cross-component-test.json): mandate, data, REVIEW HOLD and pending AI review also prevent decision readiness. Explain that Codex/ChatGPT performed the separate arithmetic check and the student subsequently accepted its historical illustrative results and assumptions, subject to limitations, without approving an IBM investment or live system use. **[PENDING STUDENT DEMONSTRATION AND TIMESTAMP]**
4. Explain credentials, cache, licensing limits, reproducibility and student-owned Locked Changed-Input evidence without asking AI to create the prediction.

## Video 3 — Investment committee (≤8:00)

1. **Open with the application running live and the disclosure.** Lead with the student's investment action and system-use recommendation. **[PENDING STUDENT DECISION]**
2. Show dated source evidence, reviewed DCF range, portfolio impact, decision gates, conditions and reversal triggers.
3. Explain contradictory inputs, limitations and the committee ask. **[PENDING STUDENT JUDGMENT]**

Record each title, stable URL, actual duration and timestamped evidence index in the submission manifest. Public or Unlisted access and corrected plain-text transcripts are required under the transcribed instructions.
