# Decisions under review

- BR-01 ASSUMPTION. Floor the converted equity of each CCPS position separately. See test_fractional_ccps_per_position. Review before using fractional ratios.
- BR-01 ASSUMPTION. The round solver supplies pending conversion shares and pool top-up separately. Clear those fields when posting them to positions to prevent double counting.
- BR-03 and BR-07 use one loop starting at zero to avoid overshooting the minimum pool after price flooring. One pass computes conversions, issuance and a new top-up. Conversion shares enter post-round FD once and pricing FD only with the flag enabled.
- ASSUMPTION. A 100% ungranted target cannot coexist with an investor issue. Reject it before iteration.
- ASSUMPTION. Conversion and allocation adapters use the provisional contracts described in architecture.md. No missing rule silently defaults to a zero allocation.
