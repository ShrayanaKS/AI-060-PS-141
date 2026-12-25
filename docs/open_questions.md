# Questions for design review

- Should two positions worth 1.5 equivalent shares each count as 2 (floor each) or 3 (aggregate first)? The current ASSUMPTION is 2.
- Can the round solver supply pending share counts using CompanyState.conversion_shares and CompanyState.top_up and clear them after posting? This is an ASSUMPTION for the first register tests.
- Confirm the conversion output format, default CCD rate handling, converted security type and treatment of leftover cash before connecting the team modules.
- Confirm whether pro-rata allocations are shares or cash and whether the pre-issue count for anti-dilution includes converted shares.
- Confirm rejection of a 100% pool target. T03b has no specified fixture in the plan and remains open.
