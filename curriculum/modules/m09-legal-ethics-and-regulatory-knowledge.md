# M09 · Legal, ethics and regulatory knowledge

**Stage:** Professional judgment  
**Project:** P10 · Production reliability and incident command  
**Prerequisites:** None  
**Topics:** 48 · **Invariants:** 6

## Why this module exists

A profitable strategy that violates market-abuse, reporting or licensing rules is a liability, not alpha. Traders and developers need to recognise the boundary before compliance has to explain it.

## Topics

### Market abuse

- Market manipulation
- Spoofing
- Layering
- Wash trading
- Manipulative quotes
- Market abuse

### Information controls

- Insider information
- MNPI
- Front-running
- Cross-trading
- Restricted lists
- Pre-clearance
- Information barriers
- Chinese walls

### Supervision and records

- Supervisory requirements
- Recordkeeping
- Trade reporting
- Best execution
- Order marking
- Regulatory reporting
- Disclosure requirements

### Algorithmic and market controls

- Algorithmic trading controls
- Kill-switch requirements
- Testing and certification
- Change management
- Exchange penalties
- Short-sale locate rules

### Clients, conflicts and financial crime

- Unlicensed solicitation
- Anti-bribery rules
- Privacy laws
- Cybersecurity obligations
- AML/KYC
- Sanctions
- Client-versus-proprietary obligations
- Conflicts of interest
- Fiduciary duty
- Misleading performance reporting

### Models, IP and data

- Model governance
- Intellectual-property boundaries
- Open-source licensing
- Data licensing
- Vendor contracts
- Redistribution restrictions
- Algorithm ownership
- Export controls
- Alternative-data governance and provenance
- Web-scraping terms and robots
- Personal data in alternative datasets

## Invariants you must be able to state

1. Every order is marked with its capacity, strategy and client or proprietary origin.
2. MNPI is contained before a trade is discussed, not after.
3. A model or data set has a licence that permits the intended use and redistribution.
4. Alternative data has a licence, provenance record and permitted-use boundary before it enters research.
5. A kill switch is tested, reachable and owned.
6. A marketing claim is reconcilable to the audited track record.

## Build

Write a pre-trade compliance checklist and a tabletop incident exercise for a spoofing alert, a data-licence breach and a kill-switch failure.

## Financial interpretation

Regulatory risk is a tail risk with a legal bill. The cheapest control is a clear boundary before the trade.

## Evidence

- Project: [P10 · Production reliability and incident command](../projects/P10-reliability/README.md)
- Stack: Rust, Python, shell
- Definition of done:
  - Kill switch is reachable and tested.
  - Restart is deterministic from durable state.
  - Failover cannot split-brain.
  - Post-mortem separates trigger, root cause and contributing factors.

## Next step

Continue with [M10 · Exchange and protocol engineering](m10-exchange-and-protocol-engineering.md).
