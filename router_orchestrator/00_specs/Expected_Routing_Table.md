# Expected Routing Table (Sample Inputs 1~16)

| ID | Input Text | Detected Mode | Secondary Mode | Target Engine | Reason (Router Logic) |
|----|------------|---------------|----------------|---------------|------------------------|
| 01 | "Matrikines are not inert debris but pro-repair signaling fragments." | thesis_mode | None | deep_thesis_builder | Strong assertion challenging a conventional view. Requires evidence weighting and advocacy. |
| 02 | "Injectable matrix deserves translational attention in anti-aging." | thesis_mode | None | deep_thesis_builder | Clear position/claim requiring justification and translational evidence defense. |
| 03 | "The progressive stiffening of the ECM is the primary driver of stem cell depletion in aging." | thesis_mode | None | deep_thesis_builder | Strong causal claim ("primary driver") that needs to be defended against alternative hypotheses. |
| 04 | "What are the current research trends linking ECM and longevity?" | exploration_mode | None | exploration_mapper | Explicit request for trends and mapping. No specific claim is provided to defend. |
| 05 | "Which themes are rising in recent ECM-related longevity studies?" | exploration_mode | None | exploration_mapper | Asks for cluster identification ("themes") and temporal shifts ("rising"). |
| 06 | "Show me the evidence landscape for decellularized ECM in systemic rejuvenation." | exploration_mode | None | exploration_mapper | Intent is to map the distribution of evidence (signal vs. noise), not to prove it works. |
| 07 | "Give me a broad overview of ECM in aging." | broad_review_mode | None | broad_review_builder | Keyword "overview" with a broad topic. Educational intent without advocacy pressure. |
| 08 | "Make an educational lecture outline on ECM and regeneration." | broad_review_mode | None | broad_review_builder | Explicitly requests "educational lecture outline" for a general topic. |
| 09 | "Summarize the basic biology of the extracellular matrix." | broad_review_mode | None | broad_review_builder | Foundation-level request ("basic biology"). Requires balanced synthesis. |
| 10 | "Map the field first, then propose the strongest thesis worth defending." | exploration_mode | thesis_mode | exploration_mapper (Primary) | Explicit mixed sequence. Requires landscape mapping first, then candidate thesis handoff generation. |
| 11 | "Show me trends and also suggest one claim to build a lecture around." | exploration_mode | thesis_mode | exploration_mapper (Primary) | Asks for trend analysis combined with thesis extraction. Triggers mixed-mode decomposition rule. |
| 12 | "Give me an overview of ECM aging, and defend the claim that crosslinking is the main culprit." | broad_review_mode | thesis_mode | broad_review_builder (Primary) | Requests general context followed by a specific argument. Requires staged execution plan. |
| 13 | "현재 ECM과 longevity의 연구 경향이 어떻게 변하고 있는지 알고 싶어" | exploration_mode | None | exploration_mapper | 명시적 트렌드/변화 질문. |
| 14 | "ECM과 노화의 관계를 개괄적으로 설명해줘" | broad_review_mode | None | broad_review_builder | 개괄적 설명 요청. |
| 15 | "Matrikine은 단순 분해산물이 아니라 재생 신호로 봐야 한다고 방어해줘" | thesis_mode | None | deep_thesis_builder | 명시적 주장 방어 요청. |
| 16 | "먼저 ECM-longevity 분야를 정리하고, 그 다음 가장 방어할 만한 thesis를 하나 골라줘" | exploration_mode | thesis_mode | exploration_mapper (Primary) | 탐색 후 주장 추출의 혼합형 요청. |
