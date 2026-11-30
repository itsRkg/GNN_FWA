# B3 stories (synthetic data — numbers come from the B3 outputs, not from the planted truth)

All findings are **review signals**, not accusations. Synthetic data.

## Portfolio
- 20,000 policies, 44,438 members, premium Rs 44.63 crore. 6,006 claims (+1,500 extension claims on the same hospital stays).
- Loss ratio 74.9% (claimed loss ratio 102.1%). Average claim Rs 60,716. 12.6% of decided claims were rejected.
- Early claim rate (within 90 days of policy start): new business 21.2%, renewal 25.8%, port/rollover 26.7%.

## Agent story (policy 360 / onboarding card)
- Agent AG662930 (Kiaan Basu, Agency, branch Delhi Branch 18): 43 policies (31 new business), 34 claims, LR 145.7%.
- New business early claim rate 90.6% vs 16.7% for the same branch.
- 16 of the agent's 34 claims in Delhi (47%) went to BEDI HOSPITAL, which takes 5.8% of the city's claims -> lift 8.1x.

## Hospital 360
- CHAR MEMORIAL HOSPITAL (Mumbai): median claimed Rs 2.02 lakh for ICD block K80-K87 vs Rs 1.01 lakh at other Mumbai hospitals -> cost index 2.00x (n=14 vs 80 peers).
- Median stay 4 days vs 3 for peers: stays are similar or only slightly longer, so most of the gap is price.

## Claim 360 examples
- C6181304: New business policy, admitted 21 days after issue, IV Endocrine, nutritional and metabolic diseases > E10-E14 > E119 Type 2 diabetes mellitus without complications; claimed Rs 0.75 lakh (218% of the city median for the block); signals: Early claim on a new policy, Chronic diagnosis soon after issue, not declared, Hospital costs well above city peers for this diagnosis.
- C9992845: New business policy, admitted 40 days after issue, IV Endocrine, nutritional and metabolic diseases > E10-E14 > E115 Type 2 diabetes mellitus with peripheral circulatory complications; claimed Rs 0.56 lakh (149% of the city median for the block); signals: Early claim on a new policy, Chronic diagnosis soon after issue, not declared, Unusually long stay for this diagnosis.
- C1792247: Renewal policy, admitted 156 days after issue, I Certain infectious and parasitic diseases > A00-A09 > A099 Gastroenteritis and colitis of unspecified origin; claimed Rs 0.37 lakh (140% of the city median for the block); signals: none.

## Extension chain
- Episode C7762682: 7 claims, amounts Rs 2.92 lakh -> Rs 3.58 lakh -> Rs 5.08 lakh -> Rs 7.21 lakh -> Rs 10.56 lakh -> Rs 14.77 lakh -> Rs 21.11 lakh.

## Review signals across the book
- Early claim on a new policy: 734 claims (9.78%)
- Chronic diagnosis soon after issue, not declared: 35 claims (0.47%)
- Hospital costs well above city peers for this diagnosis: 121 claims (1.61%)
- Agent's claims concentrated at this hospital: 21 claims (0.28%)
- Unusually long stay for this diagnosis: 128 claims (1.71%)
- Long chain of extension claims: 175 claims (2.33%)
- 1129 of 7506 claims (15.0%) trip at least one signal; these are the review queue.

## Data quality
- Hierarchy names under more than one boss: 2 (AM PRIYA PRABHAKAR -> TEJAS SHROFF / YASH SOMAN; BM PALLAVI KAKAR -> ALKA WABLE / OVIYA KRISHNAN)
- Extension claims whose parent is missing (orphans): 0 
- Claim rows with ROHINI code on the row: 6419 (85.5%)
- Claim rows linked to ROHINI via hospital code / name: 1060 
- Claim rows that could not be linked to a ROHINI code: 27 (23 extra hospital records created)
- Hospital name spellings (distinct raw names / hospitals): 535 (244 hospitals)
- Claim rows with hospital_code filled: 3014 (40.2%)
