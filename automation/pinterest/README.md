# Petite Chic Finds — Pinterest automation

Phase 1: review-only editorial queue. Run `python automation/pinterest/prepare.py --start 2027-01-04` from the repository root. Produces a CSV with four draft concepts, keyword hypotheses, formats and dates. No external requests or publication. Python 3 standard library only.

Before publication: validate keywords against Pinterest Trends; verify product availability, petite sizing, image rights and affiliate program permissions; add real destination URLs and clear disclosures; approve each draft. Do not treat generated ideas as measured trends or product endorsements.

Next phases: inspect existing blog content and localization conventions; connect authorized analytics and Pinterest publishing integration; add original creative assets; validate links; add approval-gated scheduling and performance feedback. Keep credentials in secret storage, never in this public repository. Do not enable scheduled publishing until integration and review tests pass.
