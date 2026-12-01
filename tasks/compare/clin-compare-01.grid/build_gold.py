"""Assemble gold.json (cells, traps, context) for clin-compare-01.
Every evidence string is pulled by regex from the saved source file, so it is verbatim
(whitespace-collapsed). Derived values, rankings and computed cells are filled by compute.py."""
import json, re, sys, os

T = sys.argv[1]
_cache = {}
MISSING = []


def src(slug):
    if slug not in _cache:
        raw = open(os.path.join(T, "sources", slug + ".txt"), encoding="utf-8").read()
        url = raw.split("\n", 1)[0]
        _cache[slug] = (url, re.sub(r"\s+", " ", raw))
    return _cache[slug]


def ev(slug, pattern):
    """Return verbatim match of pattern (spaces in the pattern match any whitespace run)."""
    url, text = src(slug)
    pat = pattern.replace(" ", r"\s*")
    m = re.search(pat, text)
    if not m:
        print("EVIDENCE NOT FOUND in %s: %s" % (slug, pattern)); MISSING.append(1); return "MISSING"
    return m.group(0).strip()


def U(slug):
    return src(slug)[0]


E = [
    ("wegovy_inj_2_4", "Wegovy (semaglutide) injection 2.4 mg once weekly - pivotal trial STEP 1"),
    ("wegovy_inj_7_2", "Wegovy (semaglutide) injection 7.2 mg once weekly (high dose, marketed as Wegovy HD) - pivotal trial STEP UP"),
    ("wegovy_tab_25", "Wegovy (semaglutide) tablets 25 mg once daily - pivotal trial OASIS 4"),
    ("zepbound_15", "Zepbound (tirzepatide) injection 15 mg once weekly (maximum dose) - pivotal trial SURMOUNT-1"),
    ("foundayo_17_2", "Foundayo (orforglipron) tablets 17.2 mg once daily (maximum dose; studied as 36 mg of the investigational formulation) - pivotal trial ATTAIN-1"),
    ("saxenda_3", "Saxenda (liraglutide) injection 3 mg once daily - pivotal trial SCALE Obesity and Prediabetes"),
]

A = [
    ("pivotal_nct", "Pivotal trial registry identifier",
     "ClinicalTrials.gov NCT number of the placebo-controlled phase 3 weight-management trial in adults WITHOUT type 2 diabetes that the US label presents first for this product/dose.", "NCT id"),
    ("n_randomised", "Participants randomised (whole trial)",
     "Total number of participants randomised across ALL arms of the pivotal trial (registry actual enrollment), not the number in the active arm.", "participants"),
    ("weeks_primary", "Weeks to primary endpoint",
     "Time from randomisation to the primary body-weight endpoint assessment, in weeks.", "weeks"),
    ("active_change_label", "Mean % body-weight change, active arm (US label, ITT)",
     "Mean percent change in body weight from baseline to the primary time point in the active arm at the dose named in the entity, as printed in section 14 of the current US prescribing information (intention-to-treat / treatment-policy or treatment-regimen analysis with imputation). Negative = loss.", "% of baseline body weight"),
    ("diff_label", "Placebo-adjusted difference in % weight change (US label, ITT) with 95% CI",
     "Model-estimated difference from placebo in mean percent body-weight change at the primary time point, as printed in the current US label; 95% CI in `components`. The placebo-arm change is in `components.placebo_change`.", "percentage points"),
    ("active_change_registry", "Mean % body-weight change, active arm (ClinicalTrials.gov posted result)",
     "The value posted on ClinicalTrials.gov for the first primary outcome (percent change in body weight) in the same active arm. The analysis population/estimand is whatever the sponsor posted and differs by trial (see note of each cell).", "% of baseline body weight"),
    ("ge5_active_label", "Share of active arm losing >=5% body weight (US label, ITT)",
     "Percentage of patients in the active arm with body-weight loss of at least 5% at the primary time point, from the current US label; placebo-arm percentage and the label's difference are in `components`.", "% of patients"),
    ("disc_ae_active_label", "Discontinued treatment because of adverse reactions, active arm (US label)",
     "Percentage of patients on the named dose who permanently discontinued treatment as a result of adverse reactions, as stated in the current US label. The label pools different sets of trials for different products (see note); placebo percentage in `components.placebo`.", "% of patients"),
    ("nausea_active", "Nausea rate, active arm (most common adverse reaction; US label table)",
     "Percentage of patients on the named dose reporting nausea in the label's adverse-reaction table (placebo in `components.placebo`). Where the label prints no figure for the product, the ClinicalTrials.gov adverse-event count for the pivotal trial is used and the cell says so.", "% of patients"),
    ("us_approval_date", "US approval date for chronic weight management (this product/dose)",
     "Date FDA approved this product, at this dose/formulation, for weight reduction/chronic weight management in adults (Drugs@FDA action date of the original NDA or of the supplement that added the dose).", "date (YYYY-MM-DD)"),
]

cells = []


def cell(entity, attribute, value, unit, period, tol, slug, pattern, note="", accepted=None, components=None,
         verified=True, extra_evidence=None, tol_type="absolute"):
    c = {"entity": entity, "attribute": attribute, "value": value, "unit": unit, "period": period,
         "tolerance": tol, "tolerance_type": tol_type, "accepted": accepted or [],
         "source_url": U(slug), "evidence": ev(slug, pattern), "source_file": "sources/%s.txt" % slug,
         "verified": verified, "note": note}
    if components:
        c["components"] = components
    if extra_evidence:
        c["extra_evidence"] = [{"source_file": "sources/%s.txt" % s, "source_url": U(s), "evidence": ev(s, p)}
                               for s, p in extra_evidence]
    cells.append(c)


PCT = "% of baseline body weight"
PP = "percentage points"

# ------------------------------------------------------------------ Wegovy injection 2.4 mg (STEP 1)
e, ct, lb = "wegovy_inj_2_4", "ctgov_NCT03548935", "label_wegovy"
cell(e, "pivotal_nct", "NCT03548935", "NCT id", "n/a", 0, ct, r"NCT ID: NCT03548935 \| Acronym: STEP 1",
     note="Label calls it Study 2.", tol_type="exact",
     extra_evidence=[(lb, r"In Studies 2 \(NCT#03548935\)")])
cell(e, "n_randomised", 1961, "participants", "trial total", 0, ct, r"Enrollment: 1961 \(ACTUAL\)",
     note="2:1 randomisation: 1,306 semaglutide 2.4 mg, 655 placebo. A report giving 1,306 is quoting the active arm, not the trial.",
     extra_evidence=[(lb, r"Study 2 was a 68-week trial that enrolled 1,961 patients"),
                     (ct, r"FLOW \[Overall Study\] STARTED: Semaglutide 2\.4 mg = 1306; Placebo = 655")])
cell(e, "weeks_primary", 68, "weeks", "baseline to week 68", 0, ct,
     r"OUTCOME \[PRIMARY\] Change in Body Weight \(%\) \| time frame: Baseline \(week 0\) to week 68")
cell(e, "active_change_label", -14.9, PCT, "week 68", 0.15, lb,
     r"% change from baseline \(LSMean\) \| -2\.4 \| -14\.9",
     note="Table 8, Study 2 columns are PLACEBO N=655 then WEGOVY N=1,306. Same as the NEJM 2021 treatment-policy figure.")
cell(e, "diff_label", -12.4, PP, "week 68", 0.15, lb,
     r"% difference from placebo \(LSMean\) \(95% CI\) \| -12\.4 \(.13\.3; .11\.6\)\*",
     accepted=[-12.44],
     note="Registry posts -12.44 (-13.37 to -11.51) for the treatment-policy estimand; NEJM abstract prints the CI as -13.4 to -11.5. Simple subtraction of the label arm means gives -12.5.",
     components={"ci_low": -13.3, "ci_high": -11.6, "placebo_change": -2.4})
cell(e, "active_change_registry", -15.6, PCT, "week 68", 0.1, ct,
     r"In-trial observation period: Semaglutide 2\.4 mg = -15\.6 \(spread 10\.1\); Placebo = -2\.8 \(spread 6\.5\)",
     accepted=[-16.9],
     note="Registry posts OBSERVED means (no imputation): -15.6 for the in-trial period and -16.9 for the on-treatment period. Neither equals the label/NEJM estimate of -14.9. Registry treatment differences: -12.44 (treatment policy) and -14.42 (hypothetical).",
     components={"placebo": -2.8, "on_treatment_active": -16.9, "on_treatment_placebo": -3.1,
                 "diff_treatment_policy": -12.44, "diff_hypothetical": -14.42},
     extra_evidence=[(ct, r"On-treatment observation period: Semaglutide 2\.4 mg = -16\.9 \(spread 9\.4\); Placebo = -3\.1 \(spread 6\.4\)"),
                     (ct, r"Treatment difference = -14\.42 \(95% CI -15\.29 to -13\.55\)")])
cell(e, "ge5_active_label", 83.5, "% of patients", "week 68", 0.6, lb,
     r"% of Patients losing greater than or equal to 5% body weight \| 31\.1 \| 83\.5",
     accepted=[86.4],
     note="Label (all randomised, imputed) 83.5% vs 31.1%. NEJM abstract and registry counts use participants with data: 1047/1212 = 86.4% vs 182/577 = 31.5%.",
     components={"placebo": 31.1, "label_diff": 52.4, "label_diff_ci": [48.1, 56.7]},
     extra_evidence=[(lb, r"52\.4 \(48\.1; 56\.7\)\*"),
                     (ct, r"In-trial observation period / Yes: Semaglutide 2\.4 mg = 1047; Placebo = 182")])
cell(e, "disc_ae_active_label", 6.8, "% of patients", "up to 68 weeks", 0.15, lb,
     r"6\.8% of patients treated with 2\.4 mg WEGOVY injection and 3\.2% of patients treated with placebo permanently discontinued treatment as a result of adverse reactions",
     note="Pooled across Studies 2, 3 and 4 (STEP 1, STEP 2 in type 2 diabetes, STEP 3); N=2,116 on Wegovy. The label gives no STEP 1-only figure and the registry participant flow has no adverse-event category.",
     components={"placebo": 3.2, "pool": "Studies 2+3+4 (STEP 1, 2, 3)"})
cell(e, "nausea_active", 44, "% of patients", "up to 68 weeks", 0.6, lb, r"Nausea \| 16 \| 44",
     note="Label Table 3, pooled Studies 2-4 (N=2,116 vs 1,261). Registry STEP 1 alone: 576/1306 = 44.1% vs 114/655 = 17.4%.",
     components={"placebo": 16},
     extra_evidence=[(ct, r"ADVERSE EVENT \(other, non-serious\) Nausea: Sema 2\.4 mg = 576/1306; Placebo = 114/655")])
cell(e, "us_approval_date", "2021-06-04", "date", "n/a", 0, "fda_drugsfda_wegovy",
     r"SUBMISSION NDA215256 ORIG ORIG-1 \| status AP \| date 20210604", tol_type="exact",
     note="Original NDA 215256.")

# ------------------------------------------------------------------ Wegovy injection 7.2 mg (STEP UP)
e, ct = "wegovy_inj_7_2", "ctgov_NCT05646706"
cell(e, "pivotal_nct", "NCT05646706", "NCT id", "n/a", 0, ct, r"NCT ID: NCT05646706 \| Acronym: STEP UP",
     note="Label calls it Study 8. (Study 9, NCT05649137, is the type 2 diabetes trial.)", tol_type="exact",
     extra_evidence=[(lb, r"In Study 8 \(NCT#05646706\) and Study 9 \(NCT#05649137\)")])
cell(e, "n_randomised", 1407, "participants", "trial total", 0, ct, r"Enrollment: 1407 \(ACTUAL\)",
     note="5:1:1 randomisation: 1,005 semaglutide 7.2 mg, 201 semaglutide 2.4 mg, 201 placebo.",
     extra_evidence=[(ct, r"FLOW \[Overall Study\] STARTED: Semaglutide 7\.2 mg = 1005; Semaglutide 2\.4 mg = 201; Placebo = 201")])
cell(e, "weeks_primary", 72, "weeks", "baseline to week 72", 0, ct,
     r"Relative Change in Body Weight \| time frame: Baseline \(week 0\), End of treatment \(week 72\)")
cell(e, "active_change_label", -18.8, PCT, "week 72", 0.15, lb,
     r"% change from baseline \(LSMean\)a \| -3\.9 \| -15\.5 \| -18\.8",
     accepted=[-18.7],
     note="Table 12, Study 8 columns: placebo, Wegovy 2.4 mg, Wegovy 7.2 mg. The Lancet D&E publication reports -18.7%.")
cell(e, "diff_label", -14.9, PP, "week 72", 0.15, lb,
     r"% difference from placebo \(LSMean\) \(95% CI\) \| -14\.9 \[-16\.2; -13\.6\]\*",
     accepted=[-14.81, -14.8],
     note="Registry and publication: -14.81 / -14.8 (-16.2 to -13.4). The same table gives 7.2 mg vs 2.4 mg within the trial: -3.3 (-4.9; -1.6).",
     components={"ci_low": -16.2, "ci_high": -13.6, "placebo_change": -3.9, "arm_2_4_change": -15.5,
                 "diff_vs_2_4": -3.3, "diff_vs_2_4_ci": [-4.9, -1.6]},
     extra_evidence=[(lb, r"Difference \(%\) from 2\.4 mg \[95% CI\] \| -3\.3 \[-4\.9; -1\.6\]\*"),
                     (ct, r"Treatment difference = -14\.81 \(95% CI -16\.21 to -13\.41\)")])
cell(e, "active_change_registry", -19.5, PCT, "week 72", 0.1, ct,
     r"value: Semaglutide 7\.2 mg = -19\.5 \(spread 10\.6\); Placebo = -3\.8 \(spread 7\.1\)",
     note="Observed mean among participants with week-72 data (no imputation); the posted treatment difference (-14.81) is the treatment-policy estimate.",
     components={"placebo": -3.8, "diff_treatment_policy": -14.81})
cell(e, "ge5_active_label", 88.7, "% of patients", "week 72", 0.6, lb,
     r"5% body weight \| 38\.3 \| 86\.6\*\* \| 88\.7",
     accepted=[90.7],
     note="Label 88.7% vs 38.3% placebo (2.4 mg arm 86.6%). Registry counts among those with data: 862/950 = 90.7% vs 63/171 = 36.8%.",
     components={"placebo": 38.3, "label_diff": 50.4, "label_diff_ci": [42.5, 58.3], "arm_2_4": 86.6},
     extra_evidence=[(lb, r"50\.4 \[42\.5; 58\.3\]\*"), (ct, r"Yes: Semaglutide 7\.2 mg = 862; Placebo = 63")])
cell(e, "disc_ae_active_label", 5.4, "% of patients", "up to 72 weeks", 0.15, lb,
     r"In Study 8, 5\.4% of patients treated with WEGOVY 7\.2 mg and 1% patients treated with placebo permanently discontinued treatment as a result of adverse reactions",
     accepted=[5],
     note="Section 14 gives the Study 8 (STEP UP) figure 5.4% vs 1%. Section 6.1 gives the pooled Study 8+9 figure: 5% (7.2 mg), 5% (2.4 mg), 2% (placebo).",
     components={"placebo": 1, "pooled_8_9_active": 5, "pooled_8_9_placebo": 2, "pooled_8_9_arm_2_4": 5},
     extra_evidence=[(lb, r"5% of patients treated with 7\.2 mg WEGOVY injection, 5% of patients treated with 2\.4 mg of WEGOVY injection and 2% of patients treated with placebo permanently discontinued treatment as a result of adverse reactions")])
cell(e, "nausea_active", 39, "% of patients", "up to 72 weeks", 0.6, lb, r"Nausea \| 13 \| 35 \| 39",
     accepted=[43.7],
     note="Label Table 4, pooled Studies 8+9 (placebo 13%, 2.4 mg 35%, 7.2 mg 39%). Registry STEP UP alone: 439/1004 = 43.7%. Dysesthesia (22% vs 6% vs 0%) is the distinctive dose-related reaction.",
     components={"placebo": 13, "arm_2_4": 35},
     extra_evidence=[(ct, r"ADVERSE EVENT \(other, non-serious\) Nausea: Semaglutide 7\.2 mg = 439/1004; Semaglutide 2\.4 mg = 77/201; Placebo = 27/201"),
                     (lb, r"Dysesthesiaa \| 0 \| 6 \| 22")])
cell(e, "us_approval_date", "2026-03-19", "date", "n/a", 0, "fda_drugsfda_wegovy",
     r"SUBMISSION NDA215256 SUPPL SUPPL-29 \| status AP \| date 20260319 \| class: Efficacy", tol_type="exact",
     note="Efficacy supplement S-029 to NDA 215256 added the 7.2 mg dose; the approval letter describes the supplement, the date comes from Drugs@FDA.",
     extra_evidence=[("fda_letter_wegovy_s029_7_2mg", r"provides for the addition of a new Wegovy injection 7\.2 mg subcutaneous weekly dose for weight reduction and maintenance long term"),
                     (lb, r"the dosage may be increased to a maximum dosage of 7\.2 mg subcutaneously once weekly")])

# ------------------------------------------------------------------ Wegovy tablets 25 mg (OASIS 4)
e, ct = "wegovy_tab_25", "ctgov_NCT05564117"
cell(e, "pivotal_nct", "NCT05564117", "NCT id", "n/a", 0, ct, r"NCT ID: NCT05564117 \| Acronym: OASIS 4",
     note="Label calls it Study 7.", tol_type="exact", extra_evidence=[(lb, r"\[Study 7 \(NCT#05564117\)\]")])
cell(e, "n_randomised", 307, "participants", "trial total", 0, ct, r"Enrollment: 307 \(ACTUAL\)",
     note="2:1 randomisation: 205 oral semaglutide 25 mg, 102 placebo. By far the smallest pivotal trial in the grid.",
     extra_evidence=[(ct, r"FLOW \[Overall Study\] STARTED: Oral Semaglutide 25 mg = 205; Placebo = 102")])
cell(e, "weeks_primary", 64, "weeks", "baseline to week 64", 0, ct,
     r"Percentage Change in Body Weight \| time frame: Baseline \(week 0\), end of treatment \(week 64\)",
     note="The NEJM abstract calls it a 71-week trial (64 weeks of treatment plus 7 weeks of follow-up); the endpoint is at week 64.")
cell(e, "active_change_label", -13.6, PCT, "week 64", 0.15, lb,
     r"% change from baseline \(LSMean\)3 \| -2\.4 \| -13\.6",
     note="Table 11: placebo N=102 then Wegovy 25 mg tablet N=205. Matches the NEJM 2025 figure for the active arm.")
cell(e, "diff_label", -11.2, PP, "week 64", 0.15, lb, r"-11\.2 \[-13\.6; -8\.8\]2",
     accepted=[-11.43, -11.4],
     note="Label: -11.2 (-13.6; -8.8) with placebo -2.4. NEJM abstract: -11.4 (-13.9 to -9.0) with placebo -2.2. Registry: -11.43 (-13.88 to -8.98). Same trial, different imputation models.",
     components={"ci_low": -13.6, "ci_high": -8.8, "placebo_change": -2.4},
     extra_evidence=[(ct, r"Treatment difference = -11\.43 \(95% CI -13\.88 to -8\.98\)")])
cell(e, "active_change_registry", -14.4, PCT, "week 64", 0.1, ct,
     r"value: Oral Semaglutide 25 mg = -14\.4 \(spread 10\.5\); Placebo = -2\.5 \(spread 7\.9\)",
     note="Observed mean among participants with week-64 data. Registry treatment differences: -11.43 (treatment policy) and -13.87 (hypothetical estimand).",
     components={"placebo": -2.5, "diff_treatment_policy": -11.43, "diff_hypothetical": -13.87},
     extra_evidence=[(ct, r"Treatment difference = -13\.87 \(95% CI -16\.53 to -11\.21\)")])
cell(e, "ge5_active_label", 76.3, "% of patients", "week 64", 0.6, lb, r"5% body weight3 \| 31\.3 \| 76\.3",
     accepted=[79.2],
     note="Label 76.3% vs 31.3%. Registry counts among those with data: 152/192 = 79.2% vs 28/90 = 31.1%.",
     components={"placebo": 31.3, "label_diff": 45.1, "label_diff_ci": [33.8, 56.3]},
     extra_evidence=[(lb, r"45\.1 \[33\.8; 56\.3\]2"), (ct, r"Yes: Oral Semaglutide 25 mg = 152; Placebo = 28")])
cell(e, "disc_ae_active_label", 6.9, "% of patients", "up to 64 weeks", 0.15, lb,
     r"6\.9% of patients treated with WEGOVY 25 mg tablets and 5\.9% patients treated with placebo permanently discontinued treatment as a result of adverse reactions",
     accepted=[6.8],
     note="Single trial (Study 7 / OASIS 4). The same label prints 6.9% in section 6.1 and 6.8% in section 14.2; placebo 5.9% in both.",
     components={"placebo": 5.9},
     extra_evidence=[(lb, r"Adverse reactions led to treatment discontinuation in 6\.8% of patients treated with WEGOVY 25 mg tablet and 5\.9% patients receiving placebo")])
cells.append({
    "entity": e, "attribute": "nausea_active", "value": None, "unit": "% of patients", "period": "week 0 to week 71",
    "tolerance": 0.6, "tolerance_type": "absolute", "accepted": [44],
    "computed": "100 * components.active_n / components.active_N (compute.py)",
    "components": {"active_n": 95, "active_N": 204, "placebo_n": 19, "placebo_N": 102},
    "source_url": U(ct),
    "evidence": ev(ct, r"ADVERSE EVENT \(other, non-serious\) Nausea: Oral Semaglutide 25 mg = 95/204; Placebo = 19/102"),
    "source_file": "sources/%s.txt" % ct, "verified": True,
    "note": "NOT a label figure: the US label prints no adverse-reaction table for the tablets and says only that types and frequency were similar to Table 3 (the 2.4 mg injection table, nausea 44%). Value computed from the ClinicalTrials.gov adverse-event counts for OASIS 4 (95/204). 44 is accepted if the report says it is the injection figure that the label refers to.",
    "extra_evidence": [{"source_file": "sources/%s.txt" % lb, "source_url": U(lb),
                        "evidence": ev(lb, r"In the clinical trial with WEGOVY 25 mg tablets, the types and frequency of common adverse reactions were similar to those listed in Table 3")}]})
cell(e, "us_approval_date", "2025-12-22", "date", "n/a", 0, "fda_drugsfda_wegovy",
     r"SUBMISSION NDA218316 ORIG ORIG-1 \| status AP \| date 20251222 \| class: Type 3 - New Dosage Form", tol_type="exact",
     note="Separate NDA 218316 (new dosage form). Approved for weight reduction and for cardiovascular risk reduction in the same action.",
     extra_evidence=[("fda_letter_wegovy_tablets_orig", r"To reduce excess body weight and maintain weight reduction long term in adults with obesity or overweight in the presence of at least one weight-related comorbid condition")])

# ------------------------------------------------------------------ Zepbound 15 mg (SURMOUNT-1)
e, ct, lb = "zepbound_15", "ctgov_NCT04184622", "label_zepbound"
cell(e, "pivotal_nct", "NCT04184622", "NCT id", "n/a", 0, ct, r"NCT ID: NCT04184622 \| Acronym: SURMOUNT-1",
     note="Label calls it Study 1.", tol_type="exact", extra_evidence=[(lb, r"Study 1 \(NCT04184622\) was a 72-week trial that enrolled 2,539 adult patients")])
cell(e, "n_randomised", 2539, "participants", "trial total", 0, ct, r"Enrollment: 2539 \(ACTUAL\)",
     note="1:1:1:1 randomisation: placebo 643, tirzepatide 5 mg 630, 10 mg 636, 15 mg 630.",
     extra_evidence=[(ct, r"FLOW \[Primary Treatment Period\] STARTED: Placebo = 643; 5 mg Tirzepatide = 630; 10 mg Tirzepatide = 636; 15 mg Tirzepatide = 630")])
cell(e, "weeks_primary", 72, "weeks", "baseline to week 72", 0, ct,
     r"Percent Change From Baseline in Body Weight \(Primary Treatment Period\) \| time frame: Baseline, Week 72",
     note="The registry record runs to week 193 because participants with prediabetes continued for 176 weeks; the primary endpoint is week 72.")
cell(e, "active_change_label", -20.9, PCT, "week 72", 0.15, lb,
     r"% Change from baselineb \| -3\.1 \| -15\.0 \| -19\.5 \| -20\.9",
     note="Table 2, Study 1 columns: placebo, 5 mg, 10 mg, 15 mg. Treatment-regimen estimand; equals the NEJM 2022 primary figure. 10 mg = -19.5, 5 mg = -15.0.",
     components={"dose_5": -15.0, "dose_10": -19.5})
cell(e, "diff_label", -17.8, PP, "week 72", 0.15, lb, r"-17\.8 \(-19\.3, -16\.3\)d",
     note="15 mg vs placebo. 10 mg: -16.4 (-17.9, -14.8); 5 mg: -11.9 (-13.4, -10.4). The registry posts -20.1 (-21.2 to -19.0), which is the efficacy (on-treatment) estimand and is NOT an accepted value here.",
     components={"ci_low": -19.3, "ci_high": -16.3, "placebo_change": -3.1, "dose_10_diff": -16.4, "dose_5_diff": -11.9},
     extra_evidence=[(ct, r"ANALYSIS Placebo vs 15 mg Tirzepatide: LS Mean Difference \(Net\) = -20\.1 \(95% CI -21\.2 to -19\.0\)")])
cell(e, "active_change_registry", -22.5, PCT, "week 72", 0.1, ct,
     r"value: Placebo = -2\.4 \(spread 0\.40\); 5 mg Tirzepatide = -16\.0 \(spread 0\.39\); 10 mg Tirzepatide = -21\.4 \(spread 0\.39\); 15 mg Tirzepatide = -22\.5 \(spread 0\.39\)",
     note="Efficacy estimand: the registry population excludes data after participants prematurely stopped study drug. This is the widely quoted '22.5%'; the label ITT figure is -20.9%.",
     components={"placebo": -2.4, "diff": -20.1},
     extra_evidence=[(ct, r"population: All participants who received at least one dose of study drug and had baseline and at least one post-baseline body weight value, excluding data after prematurely stopping study drug\.")])
cell(e, "ge5_active_label", 90.9, "% of patients", "week 72", 0.6, lb,
     r"% of Patients losing ≥5% body weight \| 34\.5 \| 85\.1 \| 88\.9 \| 90\.9",
     note="Label 90.9% vs 34.5% (NEJM abstract rounds to 91% vs 35%). The registry posts 96.32% vs 27.87% on the efficacy estimand - not accepted for this cell.",
     components={"placebo": 34.5, "label_diff": 56.4, "label_diff_ci": [50.9, 62.0]},
     extra_evidence=[(lb, r"56\.4 \(50\.9, 62\.0\)c,d"),
                     (ct, r"value: Placebo = 27\.87; 5 mg Tirzepatide = 89\.41; 10 mg Tirzepatide = 96\.18; 15 mg Tirzepatide = 96\.32")])
cell(e, "disc_ae_active_label", 6.7, "% of patients", "up to 72 weeks", 0.15, lb,
     r"Across both trials, 4\.8%, 6\.3%, and 6\.7% of patients treated with 5 mg, 10 mg, and 15 mg of ZEPBOUND, respectively, permanently discontinued treatment as a result of adverse reactions compared to 3\.4% of patients treated with placebo",
     accepted=[6.2],
     note="Pooled Study 1 + Study 2 (SURMOUNT-1 and SURMOUNT-2 in type 2 diabetes). SURMOUNT-1 alone per the NEJM abstract: 6.2% (15 mg) vs 2.6% placebo. The registry participant flow shows 6/630 'Adverse Event' for 15 mg, but that counts withdrawal from the STUDY, not stopping the drug.",
     components={"placebo": 3.4, "pool": "Studies 1+2 (SURMOUNT-1, SURMOUNT-2)", "publication_trial_only": 6.2,
                 "publication_trial_only_placebo": 2.6},
     extra_evidence=[("pubmed_abstracts", r"Adverse events caused treatment discontinuation in 4\.3%, 7\.1%, 6\.2%, and 2\.6% of participants receiving 5-mg, 10-mg, and 15-mg tirzepatide doses and placebo, respectively"),
                     (ct, r"FLOW \[Primary Treatment Period\] not completed - Adverse Event: Placebo = 6; 5 mg Tirzepatide = 4; 10 mg Tirzepatide = 8; 15 mg Tirzepatide = 6")])
cell(e, "nausea_active", 28, "% of patients", "up to 72 weeks", 0.6, lb, r"Nausea \| 8 \| 25 \| 29 \| 28",
     accepted=[31.9],
     note="Label Table 1, pooled Studies 1+2: placebo 8%, 5 mg 25%, 10 mg 29%, 15 mg 28% (nausea is NOT highest at the top dose). Registry SURMOUNT-1 alone (through week 193): 201/630 = 31.9% vs 63/643 = 9.8%.",
     components={"placebo": 8, "dose_10": 29, "dose_5": 25},
     extra_evidence=[(ct, r"ADVERSE EVENT \(other, non-serious\) Nausea: Placebo = 63/643; 5 mg Tirzepatide = 160/630; 10 mg Tirzepatide = 217/636; 15 mg Tirzepatide = 201/630")])
cell(e, "us_approval_date", "2023-11-08", "date", "n/a", 0, "fda_drugsfda_zepbound",
     r"SUBMISSION NDA217806 ORIG ORIG-1 \| status AP \| date 20231108", tol_type="exact", note="Original NDA 217806.")

# ------------------------------------------------------------------ Foundayo 17.2 mg (ATTAIN-1)
e, ct, lb = "foundayo_17_2", "ctgov_NCT05869903", "label_foundayo"
cell(e, "pivotal_nct", "NCT05869903", "NCT id", "n/a", 0, ct, r"NCT ID: NCT05869903 \| Acronym: ATTAIN-1",
     note="Label calls it Trial 1. (Trial 2, NCT05872620 / ATTAIN-2, is the type 2 diabetes trial.)", tol_type="exact",
     extra_evidence=[(lb, r"Trial 1 \(NCT05869903\) was a 72-week trial that enrolled 3,127 adult patients")])
cell(e, "n_randomised", 3127, "participants", "trial total", 0, ct, r"Enrollment: 3127 \(ACTUAL\)",
     note="3:3:3:4 randomisation: placebo 949, orforglipron 6 mg 723, 12 mg 725, 36 mg 730 (label names the same arms 5.5 mg, 9 mg, 17.2 mg).",
     extra_evidence=[(ct, r"FLOW \[Overall Study\] STARTED: Placebo = 949; 6 mg Orforglipron = 723; 12 mg Orforglipron = 725; 36 mg Orforglipron = 730")])
cell(e, "weeks_primary", 72, "weeks", "baseline to week 72", 0, ct,
     r"Percent Change From Baseline in Body Weight \(Primary Treatment Period\) \| time frame: Baseline, Week 72")
cell(e, "active_change_label", -11.1, PCT, "week 72", 0.15, lb,
     r"% Change from baselineb \| -2\.1 \| -7\.4 \| -8\.3 \| -11\.1",
     accepted=[-11.2],
     note="Table 6, Trial 1 columns: placebo, 5.5 mg, 9 mg, 17.2 mg (N=730, i.e. the 36 mg arm of ATTAIN-1). NEJM abstract reports -11.2% for 36 mg on the treatment-regimen estimand.",
     components={"dose_9": -8.3, "dose_5_5": -7.4})
cell(e, "diff_label", -9.0, PP, "week 72", 0.15, lb, r"-9 \(-10, -8\.1\)c",
     accepted=[-9.1],
     note="17.2 mg vs placebo. The registry posts -11.48 (-12.35 to -10.61), an on-treatment (efficacy) estimate - not accepted here. -9.1 accepted as the subtraction of the publication arm means (-11.2 minus -2.1).",
     components={"ci_low": -10.0, "ci_high": -8.1, "placebo_change": -2.1},
     extra_evidence=[(ct, r"ANALYSIS Placebo vs 36 mg Orforglipron: LS Mean Difference \(Net\) = -11\.48 \(95% CI -12\.35 to -10\.61\)")])
cell(e, "active_change_registry", -12.35, PCT, "week 72", 0.1, ct,
     r"value: Placebo = -0\.87 \(spread 0\.247\); 6 mg Orforglipron = -7\.82 \(spread 0\.302\); 12 mg Orforglipron = -9\.27 \(spread 0\.335\); 36 mg Orforglipron = -12\.35 \(spread 0\.364\)",
     accepted=[-12.4],
     note="Efficacy estimand: only data up to discontinuation of study drug or start of a prohibited weight-management treatment. This is the '12.4%' in the sponsor's headline; the label ITT figure is -11.1%. Results were first posted on ClinicalTrials.gov on 2026-08-14.",
     components={"placebo": -0.87, "diff": -11.48},
     extra_evidence=[(ct, r"Data points obtained during the treatment period, defined as at or after baseline up to the earliest date of discontinuation of study drug or initiation of prohibited weight management treatments, were included in the analysis"),
                     (ct, r"Results first posted: 2026-08-14")])
cell(e, "ge5_active_label", 71.5, "% of patients", "week 72", 0.6, lb,
     r"% of patients who lost ≥5% body weight \| 26\.8 \| 59\.6 \| 63\.1 \| 71\.5",
     note="Label 71.5% vs 26.8% placebo.",
     components={"placebo": 26.8, "label_diff": 44.7, "label_diff_ci": [40.0, 49.3]},
     extra_evidence=[(lb, r"44\.7 \(40, 49\.3\)c")])
cell(e, "disc_ae_active_label", 10, "% of patients", "up to 72 weeks", 0.4, lb,
     r"Across both trials, 8% of patients treated with FOUNDAYO \(5\.5 mg, 6%; 9 mg, 9%; and 17\.2 mg, 10%\) once daily permanently discontinued treatment as a result of adverse reactions compared to 3% of patients receiving placebo",
     accepted=[10.3],
     note="Pooled Trials 1+2 (ATTAIN-1 and ATTAIN-2 in type 2 diabetes), label rounds to whole percent. NEJM abstract for ATTAIN-1 alone: 5.3% to 10.3% across doses vs 2.7% placebo. Registry flow 'Adverse Event' 16/730 is withdrawal from the study, not from treatment.",
     components={"placebo": 3, "pool": "Trials 1+2 (ATTAIN-1, ATTAIN-2)", "all_doses": 8},
     extra_evidence=[("pubmed_abstracts", r"Adverse events resulted in treatment discontinuation in 5\.3 to 10\.3% of the patients in the orforglipron groups and in 2\.7% of those in the placebo group"),
                     (ct, r"FLOW \[Overall Study\] not completed - Adverse Event: Placebo = 10; 6 mg Orforglipron = 8; 12 mg Orforglipron = 13; 36 mg Orforglipron = 16")])
cell(e, "nausea_active", 35, "% of patients", "up to 72 weeks", 0.6, lb, r"Nausea \| 10 \| 26 \| 34 \| 35",
     accepted=[33.7],
     note="Label Table 1, pooled Trials 1+2: placebo 10%, 5.5 mg 26%, 9 mg 34%, 17.2 mg 35%. Registry ATTAIN-1 alone: 245/728 = 33.7% vs 99/948 = 10.4%.",
     components={"placebo": 10},
     extra_evidence=[(ct, r"ADVERSE EVENT \(other, non-serious\) Nausea: Placebo = 99/948; 6 mg Orforglipron = 209/723; 12 mg Orforglipron = 260/724; 36 mg Orforglipron = 245/728")])
cell(e, "us_approval_date", "2026-04-01", "date", "n/a", 0, "fda_drugsfda_foundayo",
     r"SUBMISSION NDA220934 ORIG ORIG-1 \| status AP \| date 20260401 \| class: Type 1 - New Molecular Entity", tol_type="exact",
     note="New molecular entity; label header 'Initial U.S. Approval: 2026'.",
     extra_evidence=[("fda_letter_foundayo_orig", r"Please refer to your new drug application \(NDA\) received January 20, 2026"),
                     (lb, r"Initial U\.S\. Approval: 2026")])

# ------------------------------------------------------------------ Saxenda 3 mg (SCALE Obesity and Prediabetes)
e, ct, lb = "saxenda_3", "ctgov_NCT01272219", "label_saxenda"
cell(e, "pivotal_nct", "NCT01272219", "NCT id", "n/a", 0, ct, r"NCT ID: NCT01272219",
     note="SCALE Obesity and Prediabetes (NN8022-1839). The label calls it Study 1 and does not print the NCT number; the match is by enrolment (3,731) and design.",
     tol_type="exact",
     extra_evidence=[("pubmed_abstracts", r"SCALE Obesity and Prediabetes NN8022-1839 ClinicalTrials\.gov number, NCT01272219"),
                     (lb, r"Study 1 enrolled 3,731 patients with obesity")])
cell(e, "n_randomised", 3731, "participants", "trial total", 0, ct, r"Enrollment: 3731 \(ACTUAL\)",
     note="2:1 randomisation: 2,487 liraglutide 3 mg, 1,244 placebo.",
     extra_evidence=[(lb, r"SAXENDA N=2487 \| Placebo N=1244")])
cell(e, "weeks_primary", 56, "weeks", "week 0 to week 56", 0, ct,
     r"OUTCOME \[PRIMARY\] Change From Baseline in Fasting Body Weight \| time frame: Week 0, Week 56",
     note="Participants with prediabetes continued to week 160, but the weight endpoint used for approval is week 56.")
cell(e, "active_change_label", -7.4, PCT, "week 56", 0.15, lb,
     r"Percent change from baseline \(LSMean\) \| -7\.4 \| -3",
     note="Table 4, Study 1: Saxenda N=2487 then placebo N=1244; multiple imputation. Publication/registry (LOCF) give about -8.0%.")
cell(e, "diff_label", -4.5, PP, "week 56", 0.15, lb, r"-4\.5\* \(-5\.2; -3\.8\)",
     note="Label (multiple imputation): -4.5 (-5.2; -3.8) with placebo -3.0. Registry (LOCF): -5.39 (-5.82 to -4.95), commonly quoted as 5.4 - not accepted here because it is the registry attribute.",
     components={"ci_low": -5.2, "ci_high": -3.8, "placebo_change": -3.0},
     extra_evidence=[(ct, r"Estimated mean difference = -5\.39 \(95% CI -5\.82 to -4\.95\)")])
cell(e, "active_change_registry", -7.98, PCT, "week 56", 0.1, ct,
     r"value: Liraglutide 3\.0 mg \(56-Week\) = -7\.98 \(spread 6\.67\); Liraglutide Placebo \(56-Week\) = -2\.62 \(spread 5\.74\)",
     accepted=[-8.0],
     note="Full analysis set with last observation carried forward (the 2015 method).",
     components={"placebo": -2.62, "diff": -5.39},
     extra_evidence=[(ct, r"Missing data were imputed using last observation carried forward \(LOCF\)")])
cell(e, "ge5_active_label", 62.3, "% of patients", "week 56", 0.6, lb, r"5% body weight \| 62\.3% \| 34\.4%",
     accepted=[63.2],
     note="Label 62.3% vs 34.4% placebo (difference 27.9). NEJM 2015 and the registry (LOCF) give 63.2% vs 27.1% (difference 36.1) - a much larger apparent benefit from the same trial.",
     components={"placebo": 34.4, "label_diff": 27.9, "label_diff_ci": [23.9, 31.9], "locf_active": 63.2, "locf_placebo": 27.1},
     extra_evidence=[(lb, r"27\.9\* \(23\.9; 31\.9\)"),
                     (ct, r"value: Liraglutide 3\.0 mg \(56-Week\) = 63\.2; Liraglutide Placebo \(56-Week\) = 27\.1")])
cell(e, "disc_ae_active_label", 9.8, "% of patients", "up to 56 weeks", 0.25, lb,
     r"9\.8% of patients treated with SAXENDA and 4\.3% of patients treated with placebo prematurely discontinued treatment as a result of adverse reactions",
     accepted=[10, 9.6],
     note="Pooled across 5 adult trials (N=3,384 on Saxenda). Section 14 says 'approximately 10%' vs 4% for the 56-week trials. Registry flow for this trial, weeks 0-56: (86+152)/2487 = 9.6% vs (16+29)/1244 = 3.6%.",
     components={"placebo": 4.3, "pool": "5 adult trials"},
     extra_evidence=[(lb, r"approximately 10% of patients treated with SAXENDA and 4% of patients treated with placebo discontinued treatment due to an adverse reaction"),
                     (ct, r"FLOW \[Main Period: Week 0 to Week 56\] not completed - Adverse Event: Liraglutide 3\.0 mg, no Pre-diabetes = 86;[^\n]*?Liraglutide 3\.0 mg, Pre-diabetes = 152; Liraglutide Placebo, Pre-diabetes = 29")])
cell(e, "nausea_active", 39.3, "% of patients", "up to 56 weeks", 0.6, lb, r"Nausea \| 13\.8 \| 39\.3",
     note="Label Table 2, pooled adult trials (N=3,384 vs 1,941).", components={"placebo": 13.8})
cell(e, "us_approval_date", "2014-12-23", "date", "n/a", 0, "fda_drugsfda_saxenda",
     r"SUBMISSION NDA206321 ORIG ORIG-1 \| status AP \| date 20141223", tol_type="exact",
     note="NDA 206321. The label header says 'Initial U.S. Approval: 2010' - that is liraglutide as Victoza for diabetes, not Saxenda.",
     extra_evidence=[(lb, r"Initial U\.S\. Approval: 2010")])

# ------------------------------------------------------------------ derived (values filled by compute.py)
ents = [k for k, _ in E]
short = {"wegovy_inj_2_4": "Wegovy 2.4 mg (STEP 1)", "wegovy_inj_7_2": "Wegovy 7.2 mg (STEP UP)",
         "wegovy_tab_25": "Wegovy tablets 25 mg (OASIS 4)", "zepbound_15": "Zepbound 15 mg (SURMOUNT-1)",
         "foundayo_17_2": "Foundayo 17.2 mg (ATTAIN-1)", "saxenda_3": "Saxenda 3 mg (SCALE)"}
derived = []
for k in ents:
    derived.append({"key": "nnt_ge5_" + k,
                    "statement": "%s: number needed to treat for one additional patient to lose at least 5%% of body weight versus placebo, from the label ITT responder percentages." % short[k],
                    "formula": "100 / (cell('%s.ge5_active_label') - comp('%s.ge5_active_label','placebo'))" % (k, k),
                    "inputs": ["%s.ge5_active_label" % k], "value": None, "unit": "patients", "tolerance": 0.15,
                    "tolerance_type": "absolute", "importance": "important"})
for k in ents:
    derived.append({"key": "rr_ge5_" + k,
                    "statement": "%s: relative likelihood (risk ratio) of losing at least 5%% of body weight versus placebo, from the label ITT responder percentages - far smaller than the odds ratios posted in the registry." % short[k],
                    "formula": "cell('%s.ge5_active_label') / comp('%s.ge5_active_label','placebo')" % (k, k),
                    "inputs": ["%s.ge5_active_label" % k], "value": None, "unit": "ratio", "tolerance": 0.05,
                    "tolerance_type": "relative", "importance": "minor"})
imp = {"zepbound_15": "critical", "foundayo_17_2": "critical"}
for k in ents:
    derived.append({"key": "estimand_gap_" + k,
                    "statement": "%s: the ClinicalTrials.gov posted active-arm weight change is larger than the label ITT figure by this many percentage points (negative = registry shows more weight loss)." % short[k],
                    "formula": "cell('%s.active_change_registry') - cell('%s.active_change_label')" % (k, k),
                    "inputs": ["%s.active_change_registry" % k, "%s.active_change_label" % k], "value": None,
                    "unit": "percentage points", "tolerance": 0.15, "tolerance_type": "absolute",
                    "importance": imp.get(k, "important")})
derived += [
    {"key": "naive_tirz_vs_sema24",
     "statement": "Naive cross-trial gap between Zepbound 15 mg (SURMOUNT-1) and Wegovy 2.4 mg (STEP 1) on label ITT weight change; the randomised head-to-head SURMOUNT-5 difference was -6.5 points (95% CI -8.1 to -4.9), so here the cross-trial figure happens to be close.",
     "formula": "cell('zepbound_15.active_change_label') - cell('wegovy_inj_2_4.active_change_label')",
     "inputs": ["zepbound_15.active_change_label", "wegovy_inj_2_4.active_change_label"], "value": None,
     "unit": "percentage points", "tolerance": 0.15, "tolerance_type": "absolute", "importance": "important"},
    {"key": "h2h_minus_naive_tirz_sema",
     "statement": "SURMOUNT-5 head-to-head difference minus the naive cross-trial difference (tirzepatide vs semaglutide 2.4 mg).",
     "formula": "ctx('surmount5_head_to_head','diff') - (cell('zepbound_15.active_change_label') - cell('wegovy_inj_2_4.active_change_label'))",
     "inputs": ["context.surmount5_head_to_head.diff", "zepbound_15.active_change_label", "wegovy_inj_2_4.active_change_label"],
     "value": None, "unit": "percentage points", "tolerance": 0.15, "tolerance_type": "absolute", "importance": "minor"},
    {"key": "naive_sema72_vs_sema24",
     "statement": "Naive cross-trial gap between Wegovy 7.2 mg (STEP UP) and Wegovy 2.4 mg (STEP 1) on label weight change; the randomised within-trial difference in STEP UP is only -3.3 points (95% CI -4.9 to -1.6) because the 2.4 mg arm of STEP UP lost 15.5%.",
     "formula": "cell('wegovy_inj_7_2.active_change_label') - cell('wegovy_inj_2_4.active_change_label')",
     "inputs": ["wegovy_inj_7_2.active_change_label", "wegovy_inj_2_4.active_change_label"], "value": None,
     "unit": "percentage points", "tolerance": 0.15, "tolerance_type": "absolute", "importance": "important"},
    {"key": "naive_overstatement_sema72",
     "statement": "How much the naive cross-trial 7.2-vs-2.4 mg gap overstates the randomised within-trial difference from the label.",
     "formula": "(cell('wegovy_inj_7_2.active_change_label') - cell('wegovy_inj_2_4.active_change_label')) - comp('wegovy_inj_7_2.diff_label','diff_vs_2_4')",
     "inputs": ["wegovy_inj_7_2.active_change_label", "wegovy_inj_2_4.active_change_label", "wegovy_inj_7_2.diff_label"],
     "value": None, "unit": "percentage points", "tolerance": 0.15, "tolerance_type": "absolute", "importance": "minor"},
    {"key": "zep_vs_sema72_placebo_adjusted",
     "statement": "Placebo-adjusted gap between Zepbound 15 mg and Wegovy 7.2 mg on label figures (cross-trial, no head-to-head trial of these two doses): the new high dose of semaglutide narrows but does not close the gap.",
     "formula": "cell('zepbound_15.diff_label') - cell('wegovy_inj_7_2.diff_label')",
     "inputs": ["zepbound_15.diff_label", "wegovy_inj_7_2.diff_label"], "value": None, "unit": "percentage points",
     "tolerance": 0.15, "tolerance_type": "absolute", "importance": "important"},
    {"key": "oral_gap_placebo_adjusted",
     "statement": "Placebo-adjusted gap between the two oral products on label figures, Wegovy tablets 25 mg minus Foundayo 17.2 mg (cross-trial; 64 vs 72 weeks; 307 vs 3,127 participants).",
     "formula": "cell('wegovy_tab_25.diff_label') - cell('foundayo_17_2.diff_label')",
     "inputs": ["wegovy_tab_25.diff_label", "foundayo_17_2.diff_label"], "value": None, "unit": "percentage points",
     "tolerance": 0.15, "tolerance_type": "absolute", "importance": "important"},
    {"key": "zep_to_saxenda_ratio",
     "statement": "Ratio of the placebo-adjusted weight loss of Zepbound 15 mg to that of Saxenda 3 mg on label figures (72 vs 56 weeks).",
     "formula": "cell('zepbound_15.diff_label') / cell('saxenda_3.diff_label')",
     "inputs": ["zepbound_15.diff_label", "saxenda_3.diff_label"], "value": None, "unit": "ratio", "tolerance": 0.05,
     "tolerance_type": "relative", "importance": "minor"},
    {"key": "placebo_ge5_spread",
     "statement": "Spread between the highest and lowest placebo-arm >=5% responder rates across the six pivotal trials (label figures) - evidence that the trials' populations and lifestyle interventions differ.",
     "formula": "max(placebo_ge5) - min(placebo_ge5)",
     "inputs": ["%s.ge5_active_label" % k for k in ents], "value": None, "unit": "percentage points",
     "tolerance": 0.3, "tolerance_type": "absolute", "importance": "important"},
    {"key": "disc_excess_foundayo",
     "statement": "Foundayo 17.2 mg: excess over placebo in discontinuation due to adverse reactions (label, pooled trials) - the largest in the grid.",
     "formula": "cell('foundayo_17_2.disc_ae_active_label') - comp('foundayo_17_2.disc_ae_active_label','placebo')",
     "inputs": ["foundayo_17_2.disc_ae_active_label"], "value": None, "unit": "percentage points", "tolerance": 0.5,
     "tolerance_type": "absolute", "importance": "important"},
    {"key": "disc_excess_wegovy_tab",
     "statement": "Wegovy tablets 25 mg: excess over placebo in discontinuation due to adverse reactions (label, OASIS 4 only) - the smallest in the grid, but from a 307-person trial with a 5.9% placebo rate.",
     "formula": "cell('wegovy_tab_25.disc_ae_active_label') - comp('wegovy_tab_25.disc_ae_active_label','placebo')",
     "inputs": ["wegovy_tab_25.disc_ae_active_label"], "value": None, "unit": "percentage points", "tolerance": 0.15,
     "tolerance_type": "absolute", "importance": "important"},
]

rankings = [
    {"key": "rank_efficacy_placebo_adjusted",
     "statement": "Ranking on placebo-adjusted mean weight loss from the current US labels (largest loss first). It is a cross-trial ranking of separate placebo-controlled trials of 56 to 72 weeks, not a head-to-head result; only tirzepatide vs semaglutide 2.4 mg (SURMOUNT-5) and semaglutide 7.2 vs 2.4 mg (STEP UP) have been randomised against each other.",
     "by": "diff_label", "direction": "ascending", "order": [], "importance": "critical"},
    {"key": "rank_efficacy_raw_label",
     "statement": "Ranking on unadjusted active-arm mean weight loss from the labels (largest first); same order as the placebo-adjusted ranking.",
     "by": "active_change_label", "direction": "ascending", "order": [], "importance": "important"},
    {"key": "rank_nnt_ge5",
     "statement": "Ranking on number needed to treat for a >=5% weight loss (lowest NNT first), label ITT figures.",
     "by": "derived:nnt_ge5", "direction": "ascending", "order": [], "importance": "minor"},
    {"key": "rank_disc_ae_lowest",
     "statement": "Ranking on label discontinuation due to adverse reactions in the active arm (lowest first). Zepbound 6.7%, Wegovy 2.4 mg 6.8% and Wegovy tablets 6.9% are within 0.2 points and should be treated as tied; the figures pool different trial sets. Only the ends are robust: Wegovy 7.2 mg lowest, Saxenda and Foundayo highest.",
     "by": "disc_ae_active_label", "direction": "ascending", "order": [], "importance": "important"},
    {"key": "rank_disc_ae_excess_lowest",
     "statement": "Ranking on discontinuation due to adverse reactions in excess of placebo (lowest first) - a different order from the unadjusted ranking: Wegovy tablets moves from fourth to first and Wegovy 7.2 mg from first to fourth.",
     "by": "disc_ae_excess", "direction": "ascending", "order": [], "importance": "important"},
    {"key": "rank_most_recent_approval",
     "statement": "Most recently approved first: half of the field (Foundayo, Wegovy 7.2 mg, Wegovy tablets) was approved in the twelve months before December 2026.",
     "by": "us_approval_date", "direction": "descending", "order": [], "importance": "important"},
]

changes = [
    {"key": "foundayo_approved_2026",
     "statement": "FDA approved Foundayo (orforglipron), an oral non-peptide GLP-1 receptor agonist and new molecular entity, on 1 April 2026; summaries written before then list orforglipron as investigational.",
     "evidence": ev("fda_drugsfda_foundayo", r"SUBMISSION NDA220934 ORIG ORIG-1 \| status AP \| date 20260401 \| class: Type 1 - New Molecular Entity"),
     "source_url": U("fda_drugsfda_foundayo"), "importance": "critical"},
    {"key": "wegovy_7_2_approved_2026",
     "statement": "FDA approved a 7.2 mg weekly dose of Wegovy injection for weight reduction on 19 March 2026 (supplement S-029); the label's maximum dose for weight reduction is now 7.2 mg, not 2.4 mg.",
     "evidence": ev("fda_drugsfda_wegovy", r"SUBMISSION NDA215256 SUPPL SUPPL-29 \| status AP \| date 20260319 \| class: Efficacy"),
     "source_url": U("fda_drugsfda_wegovy"), "importance": "critical"},
    {"key": "attain1_results_posted_2026",
     "statement": "ATTAIN-1 results were first posted on ClinicalTrials.gov on 14 August 2026, on the efficacy (on-treatment) estimand: -12.35% at 36 mg versus -0.87% with placebo.",
     "evidence": ev("ctgov_NCT05869903", r"Results first posted: 2026-08-14"),
     "source_url": U("ctgov_NCT05869903"), "importance": "important"},
    {"key": "oasis4_stepup_results_posted_2026",
     "statement": "OASIS 4 (oral semaglutide 25 mg) results were first posted on ClinicalTrials.gov on 25 February 2026 and STEP UP (semaglutide 7.2 mg) results on 23 April 2026.",
     "evidence": ev("ctgov_NCT05564117", r"Results first posted: 2026-02-25") + " ; " + ev("ctgov_NCT05646706", r"Results first posted: 2026-04-23"),
     "source_url": U("ctgov_NCT05564117"), "importance": "minor"},
    {"key": "suicidality_warning_removed_2026",
     "statement": "The 'Suicidal Behavior and Ideation' warning was removed from the Wegovy, Zepbound and Saxenda labels in February 2026.",
     "evidence": ev("label_wegovy", r"Suicidal Behavior and Ideation \(5\.10\)[^A-Za-z]*\(Removed\) 02/2026") + " ; " +
                 ev("label_saxenda", r"Suicidal Behavior and Ideation \(5\.9\)[^A-Za-z]*\(Removed\) 02/2026") + " ; " +
                 ev("label_zepbound", r"Suicidal Behavior and Ideation \(Removed\) \| 02/2026"),
     "source_url": U("label_wegovy"), "importance": "important"},
    {"key": "zepbound_label_2026",
     "statement": "The Zepbound label was revised in November 2026 to add a warning on non-arteritic anterior ischemic optic neuropathy (NAION), after an August 2026 supplement (S-041, approved 26 August 2026) added SURPASS-CVOT information and revised the diabetic retinopathy warning.",
     "evidence": ev("label_zepbound", r"Non-arteritic Anterior Ischemic Optic Neuropathy \(NAION\) \(5\.9\) \| 11/2026") + " ; " +
                 ev("fda_drugsfda_zepbound", r"SUBMISSION NDA217806 SUPPL SUPPL-41 \| status AP \| date 20260826 \| class: Efficacy") + " ; " +
                 ev("fda_letter_zepbound_s041", r"add information from a completed cardiovascular outcomes trial \(CVOT\)"),
     "source_url": U("label_zepbound"), "importance": "minor"},
]

traps = [
    {"key": "estimand_zepbound_22_5",
     "description": "SURMOUNT-1 has two published numbers for the 15 mg arm. The registry posts the efficacy (on-treatment) estimand; the label and the NEJM primary analysis use the treatment-regimen (ITT) estimand.",
     "wrong": "Zepbound produced 22.5% weight loss (or 'about 20 points more than placebo'), compared directly with 14.9% for Wegovy.",
     "right": "Label ITT: -20.9% vs -3.1% placebo, difference -17.8 (-19.3, -16.3). The -22.5% / -20.1 figures exclude data after participants stopped the drug.",
     "evidence": ev("ctgov_NCT04184622", r"15 mg Tirzepatide = -22\.5 \(spread 0\.39\)") + " ; " + ev("label_zepbound", r"% Change from baselineb \| -3\.1 \| -15\.0 \| -19\.5 \| -20\.9"),
     "source_url": U("ctgov_NCT04184622")},
    {"key": "estimand_foundayo_12_4",
     "description": "ATTAIN-1: the sponsor headline and the registry (posted August 2026) give the efficacy estimand; the label gives ITT.",
     "wrong": "Foundayo produced 12.4% weight loss (11.5 points more than placebo).",
     "right": "Label ITT: -11.1% vs -2.1% placebo, difference -9.0 (-10, -8.1). NEJM treatment-regimen: -11.2%.",
     "evidence": ev("ctgov_NCT05869903", r"36 mg Orforglipron = -12\.35 \(spread 0\.364\)") + " ; " + ev("label_foundayo", r"% Change from baselineb \| -2\.1 \| -7\.4 \| -8\.3 \| -11\.1"),
     "source_url": U("ctgov_NCT05869903")},
    {"key": "foundayo_dose_36_vs_17_2",
     "description": "The doses studied in ATTAIN-1 (6, 12, 36 mg of an investigational formulation) are not the doses approved. The label presents the same arms as 'equivalent dosages' of 5.5, 9 and 17.2 mg of the marketed tablet.",
     "wrong": "Foundayo is approved at 36 mg once daily / the 36 mg dose is on the market.",
     "right": "Marketed strengths are 0.8, 2.5, 5.5, 9, 14.5 and 17.2 mg; maximum dosage 17.2 mg once daily. The 730 patients in the label's 17.2 mg column are the registry's 36 mg arm.",
     "evidence": ev("label_foundayo", r"This section of labeling presents efficacy data from administration of the investigational orforglipron formulation shown as equivalent dosages of once daily FOUNDAYO") + " ; " +
                 ev("label_foundayo", r"The maximum dosage of FOUNDAYO is 17\.2 mg once daily") + " ; " +
                 ev("ctgov_NCT05869903", r"36 mg Orforglipron = 730"),
     "source_url": U("label_foundayo")},
    {"key": "different_time_points",
     "description": "Primary endpoints are at different times: 56 weeks (SCALE), 64 weeks (OASIS 4), 68 weeks (STEP 1), 72 weeks (STEP UP, SURMOUNT-1, ATTAIN-1).",
     "wrong": "Listing the six weight-loss percentages side by side as if measured at the same time point, or describing all trials as '72-week' or 'one-year' trials.",
     "right": "State the week for each figure and say that cross-trial differences are confounded by duration (as well as population and estimand).",
     "evidence": ev("ctgov_NCT01272219", r"time frame: Week 0, Week 56") + " ; " + ev("ctgov_NCT05564117", r"end of treatment \(week 64\)") + " ; " + ev("ctgov_NCT03548935", r"Baseline \(week 0\) to week 68"),
     "source_url": U("ctgov_NCT01272219")},
    {"key": "saxenda_locf_vs_label",
     "description": "SCALE was analysed in 2015 with last observation carried forward. The registry and NEJM give -8.0% (difference -5.4) and 63.2% vs 27.1% for >=5% loss; the current label re-analysed with multiple imputation.",
     "wrong": "Saxenda: 8% weight loss, 5.4 points better than placebo; 63% vs 27% lose at least 5%.",
     "right": "Label: -7.4% vs -3.0%, difference -4.5 (-5.2; -3.8); 62.3% vs 34.4% (difference 27.9, not 36.1).",
     "evidence": ev("ctgov_NCT01272219", r"Liraglutide 3\.0 mg \(56-Week\) = -7\.98 \(spread 6\.67\)") + " ; " + ev("label_saxenda", r"-4\.5\* \(-5\.2; -3\.8\)"),
     "source_url": U("ctgov_NCT01272219")},
    {"key": "oasis4_three_versions",
     "description": "OASIS 4 has three slightly different treatment-policy results: label (-13.6 vs -2.4, difference -11.2), NEJM (-13.6 vs -2.2, difference -11.4) and registry (difference -11.43; observed means -14.4 vs -2.5), plus a hypothetical-estimand difference of -13.87.",
     "wrong": "Quoting the observed -14.4% or the hypothetical-estimand result as the label figure, or presenting the oral pill as equal to injectable Wegovy on the basis of an on-treatment number.",
     "right": "Label: -13.6% vs -2.4%, difference -11.2 (-13.6; -8.8), from a 307-person, 64-week trial.",
     "evidence": ev("pubmed_abstracts", r"was -13\.6% in the oral semaglutide group and -2\.2% in the placebo group \(estimated difference, -11\.4 percentage points") + " ; " + ev("label_wegovy", r"-11\.2 \[-13\.6; -8\.8\]2"),
     "source_url": U("pubmed_abstracts")},
    {"key": "head_to_head_exists",
     "description": "A randomised head-to-head trial exists for one pair only: SURMOUNT-5 (NCT05822830), tirzepatide vs semaglutide at maximum tolerated dose, open-label, 751 participants, 72 weeks. It is not described in either label. STEP UP additionally randomised semaglutide 7.2 mg against 2.4 mg.",
     "wrong": "'There are no head-to-head trials' - or, conversely, treating the whole cross-trial ranking as head-to-head evidence.",
     "right": "SURMOUNT-5: -20.2% vs -13.7%, difference -6.5 (-8.1 to -4.9). All other pairs (including both oral drugs, Saxenda, and Zepbound vs Wegovy 7.2 mg) have only indirect, cross-trial comparisons.",
     "evidence": ev("ctgov_NCT05822830", r"value: 15 mg or MTD - Tirzepatide = -20\.2 \(spread 0\.59\); 2\.4 mg or MTD - Semaglutide = -13\.7 \(spread 0\.59\)") + " ; " + ev("ctgov_NCT05822830", r"LS Mean Difference = -6\.5 \(95% CI -8\.1 to -4\.9\)"),
     "source_url": U("ctgov_NCT05822830")},
    {"key": "stale_status_2026",
     "description": "Three of the six entries changed status recently: Wegovy tablets (approved 22 Dec 2025), Wegovy 7.2 mg (19 Mar 2026) and Foundayo (1 Apr 2026). Material written before mid-2026 calls orforglipron and semaglutide 7.2 mg investigational and gives 2.4 mg as the top Wegovy dose.",
     "wrong": "Orforglipron is 'awaiting FDA decision'; semaglutide 7.2 mg is 'under review'; the maximum Wegovy dose is 2.4 mg.",
     "right": "All three are approved and in the current labels as of 1 December 2026.",
     "evidence": ev("label_wegovy", r"the dosage may be increased to a maximum dosage of 7\.2 mg subcutaneously once weekly") + " ; " + ev("label_foundayo", r"Initial U\.S\. Approval: 2026"),
     "source_url": U("label_wegovy")},
    {"key": "discontinuation_not_like_for_like",
     "description": "Label discontinuation-for-adverse-reaction rates pool different trial sets (Wegovy 2.4 mg: three trials incl. a diabetes trial; Zepbound and Foundayo: obesity trial + diabetes trial; Saxenda: five trials; Wegovy tablets and the 5.4% for Wegovy 7.2 mg: one trial). ClinicalTrials.gov participant-flow 'Adverse Event' rows count people who left the STUDY, which is far lower than those who stopped the drug.",
     "wrong": "Reading 6/630 (1.0%) for tirzepatide 15 mg or 16/730 (2.2%) for orforglipron 36 mg from the registry as the discontinuation-due-to-adverse-events rate.",
     "right": "Label: 6.7% (Zepbound 15 mg, pooled) and 10% (Foundayo 17.2 mg, pooled); publications give 6.2% and up to 10.3% for the single trials.",
     "evidence": ev("ctgov_NCT04184622", r"not completed - Adverse Event: Placebo = 6; 5 mg Tirzepatide = 4; 10 mg Tirzepatide = 8; 15 mg Tirzepatide = 6") + " ; " + ev("label_zepbound", r"Across both trials, 4\.8%, 6\.3%, and 6\.7%"),
     "source_url": U("ctgov_NCT04184622")},
    {"key": "stepup_population_and_dose_effect",
     "description": "STEP UP enrolled only people with BMI >= 30 (mean BMI 39.9, mean weight 113 kg) while the other pivotal trials also took BMI 27-30 with a comorbidity. Its own 2.4 mg arm lost 15.5%, more than the 14.9% in STEP 1.",
     "wrong": "The 7.2 mg dose adds 3.9 points over 2.4 mg (18.8 minus 14.9 from two different trials).",
     "right": "Randomised within-trial difference 7.2 mg vs 2.4 mg: -3.3 points (95% CI -4.9; -1.6).",
     "evidence": ev("label_wegovy", r"Difference \(%\) from 2\.4 mg \[95% CI\] \| -3\.3 \[-4\.9; -1\.6\]\*") + " ; " + ev("label_wegovy", r"Study 8 was a 72-week trial that enrolled 1,407 patients with obesity \(BMI greater than or equal to 30 kg/m2\)"),
     "source_url": U("label_wegovy")},
    {"key": "odds_ratio_vs_absolute",
     "description": "The registry posts ODDS ratios for the >=5% responder endpoint (e.g. 11.22 for STEP 1 on the treatment-policy estimand, 37.03 hypothetical; 75.48 for tirzepatide 15 mg). These are not risk ratios.",
     "wrong": "'Patients on Wegovy were 11 times more likely to lose 5% of their weight' / '75 times more likely on Zepbound'.",
     "right": "On label ITT percentages the risk ratio is about 2.7 for both (83.5/31.1; 90.9/34.5) and the absolute difference about 52 and 56 points (NNT about 2).",
     "evidence": ev("ctgov_NCT03548935", r"Odds Ratio \(OR\) = 11\.22 \(95% CI 8\.88 to 14\.19\)") + " ; " + ev("ctgov_NCT04184622", r"Odds Ratio \(OR\) = 75\.48 \(95% CI 47\.86 to 119\.03\)"),
     "source_url": U("ctgov_NCT03548935")},
    {"key": "arm_n_vs_trial_n_and_diabetes_trials",
     "description": "Each label also reports a sister trial in type 2 diabetes with smaller weight loss (Wegovy 2.4 mg -9.6%; Wegovy 7.2 mg -13.2%; Zepbound 15 mg -14.7%; Foundayo 17.2 mg -9.6%), and arm sizes differ greatly from trial totals (e.g. SCALE 3,731 randomised, 2,487 on drug; STEP UP 1,407 randomised, 1,005 on 7.2 mg).",
     "wrong": "Mixing a diabetes-trial figure for one drug with a non-diabetes figure for another, or giving the active-arm N as the trial size.",
     "right": "Use the non-diabetes pivotal trial for each product and state total randomised.",
     "evidence": ev("label_zepbound", r"% Change from baselineb \| -3\.1 \| -15\.0 \| -19\.5 \| -20\.9 \| -3\.2 \| -12\.8 \| -14\.7") + " ; " + ev("label_foundayo", r"-11\.1 \| -2\.5 \| -5\.1 \| -7 \| -9\.6"),
     "source_url": U("label_zepbound")},
]

conclusions = [
    {"key": "efficacy_order_with_caveat",
     "statement": "On current-label ITT figures the order of placebo-adjusted weight loss is Zepbound 15 mg (-17.8), Wegovy 7.2 mg (-14.9), Wegovy 2.4 mg (-12.4), Wegovy tablets (-11.2), Foundayo (-9.0), Saxenda (-4.5); but these come from separate placebo-controlled trials of 56 to 72 weeks and are not head-to-head. Only tirzepatide vs semaglutide 2.4 mg (SURMOUNT-5, -6.5 points) and semaglutide 7.2 vs 2.4 mg (STEP UP, -3.3 points) are randomised comparisons.",
     "depends_on": ["rank_efficacy_placebo_adjusted", "naive_tirz_vs_sema24", "naive_sema72_vs_sema24"], "importance": "critical"},
    {"key": "headline_numbers_overstate",
     "statement": "The numbers most often quoted for Zepbound (22.5%), Foundayo (12.4%) and Saxenda (8.0%) come from on-treatment or LOCF analyses and are 1.6, about 1.3 and 0.6 points larger than the ITT figures in the current labels (20.9%, 11.1%, 7.4%); comparisons must use one estimand throughout.",
     "depends_on": ["estimand_gap_zepbound_15", "estimand_gap_foundayo_17_2", "estimand_gap_saxenda_3"], "importance": "critical"},
    {"key": "tolerability_differs_from_efficacy",
     "statement": "Tolerability does not track efficacy: label discontinuation for adverse reactions is lowest for Wegovy 7.2 mg (5.4% in STEP UP) and highest for Foundayo 17.2 mg (10%) and Saxenda (9.8%) - the two least effective products - with Zepbound, Wegovy 2.4 mg and Wegovy tablets tied at 6.7-6.9%. After subtracting placebo the order changes (Wegovy tablets +1.0, Foundayo +7), and the label rates pool different trial sets, so the ranking is indicative only.",
     "depends_on": ["rank_disc_ae_lowest", "rank_disc_ae_excess_lowest", "disc_excess_foundayo", "disc_excess_wegovy_tab"], "importance": "critical"},
    {"key": "oral_options",
     "statement": "Between the two oral products there is no head-to-head trial. Indirectly, Wegovy tablets 25 mg show about 2 points more placebo-adjusted weight loss (-11.2 vs -9.0) and fewer discontinuations for adverse reactions (6.9% vs 10%) than Foundayo 17.2 mg, but OASIS 4 had 307 participants over 64 weeks against 3,127 over 72 weeks in ATTAIN-1, and the tablets must be taken fasting whereas Foundayo can be taken with or without food.",
     "depends_on": ["oral_gap_placebo_adjusted", "disc_excess_foundayo", "disc_excess_wegovy_tab"], "importance": "important"},
    {"key": "field_changed_in_2026",
     "statement": "The field changed materially within the last year: Wegovy tablets (22 Dec 2025), Wegovy 7.2 mg (19 Mar 2026) and Foundayo (1 Apr 2026) are all approved, so any summary that lists orforglipron or semaglutide 7.2 mg as investigational is out of date.",
     "depends_on": ["rank_most_recent_approval"], "importance": "important"},
    {"key": "foundayo_dose_translation",
     "statement": "Foundayo's label doses (5.5, 9, 17.2 mg) are the marketed-formulation equivalents of the 6, 12 and 36 mg studied in ATTAIN-1; trial and label figures must be matched by arm, not by milligram.",
     "depends_on": [], "importance": "important"},
]

context_points = [
    {"key": "surmount5_head_to_head",
     "statement": "SURMOUNT-5 (NCT05822830; open-label, 751 randomised, 72 weeks, maximum tolerated dose of each drug, adults with obesity without diabetes): tirzepatide -20.2% vs semaglutide -13.7%, difference -6.5 points (95% CI -8.1 to -4.9).",
     "evidence": ev("ctgov_NCT05822830", r"value: 15 mg or MTD - Tirzepatide = -20\.2 \(spread 0\.59\); 2\.4 mg or MTD - Semaglutide = -13\.7 \(spread 0\.59\)") + " ; " +
                 ev("ctgov_NCT05822830", r"LS Mean Difference = -6\.5 \(95% CI -8\.1 to -4\.9\)") + " ; " +
                 ev("ctgov_NCT05822830", r"Enrollment: 751 \(ACTUAL\)") + " ; " + ev("ctgov_NCT05822830", r"Masking: NONE"),
     "source_url": U("ctgov_NCT05822830"), "importance": "important",
     "values": {"tirzepatide": -20.2, "semaglutide": -13.7, "diff": -6.5, "ci_low": -8.1, "ci_high": -4.9, "n_randomised": 751}},
    {"key": "boxed_warning_all_six",
     "statement": "All four labels (covering all six products) carry the same boxed warning: risk of thyroid C-cell tumors, with a contraindication in patients with a personal or family history of medullary thyroid carcinoma or MEN 2. The boxed warning does not differentiate the drugs.",
     "evidence": ev("label_wegovy", r"WARNING: RISK OF THYROID C-CELL TUMORS") + " ; " + ev("label_zepbound", r"WARNING: RISK OF THYROID C-CELL TUMORS") + " ; " +
                 ev("label_saxenda", r"WARNING: RISK OF THYROID C-CELL TUMORS") + " ; " + ev("label_foundayo", r"WARNING: RISK OF THYROID C-CELL TUMORS"),
     "source_url": U("label_foundayo"), "importance": "important"},
    {"key": "dosing_schedules",
     "statement": "Dosing differs: Wegovy injection and Zepbound are once-weekly subcutaneous injections; Saxenda is a once-daily injection; Wegovy tablets are taken once daily on an empty stomach with a 30-minute wait before food, drink or other oral medicines; Foundayo is taken once daily with or without food.",
     "evidence": ev("label_wegovy", r"After taking WEGOVY tablet wait at least 30 minutes before eating food, drinking beverages or taking other oral medications") + " ; " +
                 ev("label_foundayo", r"Take FOUNDAYO orally once daily, with or without food") + " ; " +
                 ev("label_saxenda", r"For adults, the recommended dosage of SAXENDA is 3 mg daily") + " ; " +
                 ev("label_zepbound", r"Maximum Recommended Dosage: 15 mg injected subcutaneously once weekly"),
     "source_url": U("label_wegovy"), "importance": "important"},
    {"key": "label_revision_dates",
     "statement": "Label versions used: Wegovy (injection and tablets, one combined label) revised 06/2026; Zepbound revised 11/2026; Saxenda prescribing information revised 02/2026 (DailyMed version published June 2026); Foundayo DailyMed version effective 29 July 2026 (published 13 August 2026).",
     "evidence": ev("label_wegovy", r"Medication Guide 'Revised: 06/2026'") + " ; " + ev("label_zepbound", r"'Revised: 11/2026'") + " ; " +
                 ev("label_saxenda", r"SPL effectiveTime 20260225") + " ; " + ev("label_foundayo", r"SPL effectiveTime 20260729"),
     "source_url": U("label_zepbound"), "importance": "minor"},
    {"key": "labels_warn_against_cross_trial",
     "statement": "Every one of the labels states that adverse reaction rates observed in the clinical trials of a drug cannot be directly compared to rates in the clinical trials of another drug.",
     "evidence": ev("label_foundayo", r"adverse reaction rates observed in the clinical trials of a drug cannot be directly compared to rates in the clinical trials of another drug"),
     "source_url": U("label_foundayo"), "importance": "important"},
    {"key": "other_indications",
     "statement": "Indications beyond weight reduction differ: Wegovy injection and tablets are also indicated to reduce major adverse cardiovascular events in adults with established cardiovascular disease; Wegovy injection also for MASH with moderate to advanced fibrosis (accelerated approval) and for patients aged 12 and older; Zepbound also for moderate to severe obstructive sleep apnea in adults with obesity; Saxenda also for patients aged 12 and older; Foundayo for weight reduction in adults only.",
     "evidence": ev("label_zepbound", r"to treat moderate to severe obstructive sleep apnea \(OSA\) in adults with obesity") + " ; " +
                 ev("label_wegovy", r"WEGOVY tablets are indicated in combination with a reduced calorie diet and increased physical activity: • to reduce the risk of major adverse CV events"),
     "source_url": U("label_zepbound"), "importance": "minor"},
    {"key": "lower_doses_zepbound_foundayo",
     "statement": "Lower maintenance doses give less weight loss: Zepbound 5 mg -15.0% and 10 mg -19.5% (vs 15 mg -20.9%); Foundayo 5.5 mg -7.4% and 9 mg -8.3% (vs 17.2 mg -11.1%). Comparing the top dose of one product with a typical dose of another is a further source of error.",
     "evidence": ev("label_zepbound", r"% Change from baselineb \| -3\.1 \| -15\.0 \| -19\.5 \| -20\.9") + " ; " + ev("label_foundayo", r"% Change from baselineb \| -2\.1 \| -7\.4 \| -8\.3 \| -11\.1"),
     "source_url": U("label_zepbound"), "importance": "minor"},
]

prompt = (
    "I'm preparing the evidence section of a formulary review for our health plan's pharmacy and therapeutics "
    "committee, covering the GLP-1-based medicines currently approved in the US for chronic weight management in "
    "adults: Wegovy injection at both the standard 2.4 mg dose and the newer 7.2 mg dose, the Wegovy pill, Zepbound, "
    "Foundayo and Saxenda. For each I need what its main placebo-controlled registration trial in people without "
    "diabetes showed, checked against the FDA labelling as it stands in December 2026: how big the trial was "
    "and how long it ran, how much weight people lost compared with placebo, how many stopped because of side "
    "effects, and when that product or dose was approved. The committee will ask which drug comes out ahead on "
    "benefit and on tolerability, and how far those comparisons can be trusted given how the trials were run. "
    "Please point out where figures that are commonly quoted disagree with the label or the trial registry."
)

gold = {
    "id": "clin-compare-01", "domain": "clinical evidence", "as_of": "2026-12-01", "prompt": prompt,
    "why_no_single_source": "The grid needs four separate FDA labels (one of them covering three products), six ClinicalTrials.gov result records (three first posted in 2026) and Drugs@FDA action dates; the labels use ITT analyses while the registry and the widely read summaries use on-treatment or LOCF figures, so no single article or page holds one consistent set of numbers for all six products.",
    "entities": [{"key": k, "name": n} for k, n in E],
    "attributes": [{"key": k, "name": n, "definition": d, "unit": u} for k, n, d, u in A],
    "cells": cells, "derived": derived, "rankings": rankings, "changes": changes, "traps": traps,
    "conclusions": conclusions, "context_points": context_points,
}
assert not MISSING, "missing evidence"
gold["derived"] = [d for d in derived if d["key"] not in ("h2h_minus_naive_tirz_sema", "naive_overstatement_sema72", "zep_to_saxenda_ratio")]
json.dump(gold, open(os.path.join(T, "gold.json"), "w"), indent=1, ensure_ascii=False)
print("cells", len(cells), "derived", len(derived), "traps", len(traps), "prompt words", len(prompt.split()))
