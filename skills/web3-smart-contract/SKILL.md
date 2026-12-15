---
name: web3-smart-contract
description: "EVM smart contract auditing: reentrancy, overflow, access control, flash loans."
version: 0.1.0
author: 0xzyd
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [web3, solidity, blockchain, defi]
    related_skills: [web-exploitation, ctf-playbook]
---

# Web3 / Smart Contract Skill

## When to Use
- Auditing EVM smart contracts (Solidity) for bug bounty (Immunefi, Code4rena, Sherlock) or blockchain CTF challenges (Ethernaut, Damn Vulnerable DeFi).

## Environment
- Foundry is the toolchain: `forge test`, `cast` for on-chain calls, `anvil` for local forks. Check `foundryup` availability in the workenv; fallback: Hardhat/Node.
- *Done = `forge --version` works and a hello-world test passes.*

## Audit procedure
1. **Read the contracts fully first** — every file, including inherited contracts and library source. Note the state variables, their update sites, and every external call. Slither/Aderyn output is a triage hint list, never a substitute for reading. *Done = per-contract notes: purpose, state, external calls, trust assumptions.*
2. **Reentrancy**: every external call (`.call`, token transfer) followed by a state write, and every `payable` function that mutates balances. Check ERC-777/ERC-1155 callback hooks on both send and receive sides. *Check = exploit PoC test in Forge that asserts the balance invariant breaks.*
3. **Arithmetic**: Solidity <0.8 unchecked math; look for `unchecked {}` blocks in ≥0.8, casting truncation (`uint256→uint128`), and type overflows in loops.
4. **Access control**: functions missing `onlyOwner/onlyRole`, initializer functions callable twice (init/front-running), proxy upgrade paths where the implementation's constructor never runs, role hierarchies where a mid-tier role can escalate.
5. **Oracle & price logic**: spot-price reads from AMM pools (flash-loan-manipulable), stale Chainlink round checks missing, TWAP misuse. *Check = a Forge test that manipulates the price source and profits.*
6. **Flash-loan attack surface**: any function combining (borrow → manipulate → act) in one tx — simulate with `anvil` fork + `flashLoan` from a lending pool.
7. **Signature logic**: ECDSA malleability, missing nonce/replay protection, `ecrecover` accepting address(0), EIP-712 domain confusion.
8. *Done per step = concrete vulnerable function cited `Contract.function()` with line numbers.*

## Verification (MANDATORY)
1. **Forge PoC test is the only accepted proof**: a failing invariant test (reentrancy drain, a transfer the caller should not be able to make) that runs with `forge test -vvv` and shows the state violation. Static-analysis-only findings stay `candidate`.
2. **Fork-check against mainnet state** (`forge test --fork-url`) when the finding depends on real token balances/decimals/pool reserves.
3. Re-derive impact in value terms (how much can be drained per tx, with realistic pool sizes). No quantified impact = not a report yet.
4. Tag `CONFIRMED` (test output quoted) / `REJECTED (reason)` — a rejected finding still gets a note explaining why the imagined path fails.

## Pitfalls
- Everything depends on decimals — a "huge" gain computed on 18-decimal math against a 6-decimal token is off by 10^12.
- Mock tokens in tests mask real-world reverts (fee-on-transfer tokens, rebasing tokens) — fork-test before reporting.
- In CTF platforms, the instance contract has a `isSolved()`/selector to check win conditions — call it after the exploit test rather than guessing success.
- Slither output is ~90% noise: triage by reading, don't bulk-paste detector results into notes.

## Handoff
- Exploit PoC via Foundry → `skills/ctf-playbook` for test harness patterns.
- Off-chain API issues → `skills/api-hacking`.
- Report → `skills/bug-bounty-reporting`.
