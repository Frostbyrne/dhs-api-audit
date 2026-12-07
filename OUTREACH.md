# OUTREACH log

Report: https://frostbyrne.github.io/dhs-api-audit/ · Repo: https://github.com/Frostbyrne/dhs-api-audit · Release v1.0.0 (snapshot)

## Done (2026-12-07)
- Public repo, topics, README that leads with the findings, Pages report, release with the data snapshot and checksum.

## Ready to send — needs the user (not sent)
The DHS Program has no public issue tracker. Its channels are the **DHS User Forum** (https://userforum.dhsprogram.com, needs an account; category "STATcompiler / API") and the contact form or email listed at https://dhsprogram.com/Who-We-Are/Contact-Us.cfm. Both would be in the user's name, so this is drafted for review.

**Subject:** STATcompiler API: 11 data issues verified against final reports (residence rows, response rates, duplicate indicator IDs, …)

> Hello DHS Program team,
>
> We ran an independent, reproducible consistency audit of the STATcompiler API (all indicators × surveys, `breakdown=national` + `background`, snapshot 2026-12-07). We verified a random sample of flags against the surveys' final reports. Eleven issues are confirmed; full evidence with API URLs and report table and page references is at https://github.com/Frostbyrne/dhs-api-audit/blob/main/verify/CONFIRMED.md. The most consequential:
>
> 1. **Residence subgroup rows built from part of the sample** in 49 older surveys. Examples: VN1997 CN_BRFI_C_EVR urban/rural 0.0/0.0 vs FR104 Table 9.1 94.3/98.3; GH1993 nutrition rows exclude the three northern regions.
> 2. **SV_RESI men's response rates by residence of 100/100** in 33 surveys (MV2016 vs FR349 Table 1.1 51.1/72.7).
> 3. **Indicator IDs carrying two definitions**, both marked preferred (RH_ANCS_*, CH_DIFP_C_FAL, WS_HNDW_*, CN_FDBF_C_UNW): 1,669 survey×indicator pairs.
> 4. **Ever-married samples with unadjusted subgroup rows** (PK1991 FE_TNPG by education vs FR29 Table 4.13).
> 5. **"Knowledge of method" composites above 100%** (PH2008 110.3, RW2008 119.1, BF2021 159.1).
> 6. **Denominator fields from the wrong base** (HC_CKPL population counts; FG_PFCG; DV_FMVL 15–19 unweighted N).
>
> We also list the flag families we judged to be documented conventions, so they aren't mistaken for errors. We'd be glad to be corrected where we've misread a convention. Thank you for the API.

## Filed
- (none; no public tracker)
