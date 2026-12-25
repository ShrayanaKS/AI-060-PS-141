# Release notes

## v0.1.0-rc.1 · Core preview

This source preview runs a synthetic priced round with the Python standard library. It includes share counting, price flooring, option pool sizing, conversion iteration and event rollback.

### Changes since the original demo

- Reject invalid caps, discounts, non-finite amounts and CCD maturity dates before issuance. Zero discount and maturity on the issue date remain valid.
- Identify a failing event by its original input position after chronological sorting.
- Add automated checks, hand calculations and templates for reporting discrepancies.

### Verification and limits

Run the [demo and test suite](README.md#run-the-synthetic-round). Expect 1,187,500 fully diluted shares and Rs 3.1250 unspent. No migration is needed for the demo.

The full file loader, report generation and specialist integrations for conversions, vesting, transfers, pro-rata rights and anti-dilution remain pending. Some tests simulate these modules. This preview covers the core only.
