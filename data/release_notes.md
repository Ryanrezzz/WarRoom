# Release Notes — Smart Checkout Flow v2

**Release Date:** April 2, 2026  
**Version:** v2.2.0  
**Rollback Version:** v2.1.4

## What Changed

- **Redesigned checkout pipeline**: Replaced the legacy 5-step checkout with a streamlined 3-step flow using a new state machine architecture. This consolidates cart review, payment, and confirmation into fewer screens.
- **Smart payment routing**: Introduced intelligent payment gateway selection that automatically routes transactions through the fastest available processor based on card type and region.
- **Predictive cart suggestions**: Added an ML-powered recommendation module that suggests complementary items at the cart stage, personalized per user history.
- **Session persistence**: Checkout state is now persisted client-side so users can resume an interrupted purchase without losing their cart.

## Known Risks Identified Before Launch

- **Payment gateway timeout handling**: The new routing logic has a 15-second timeout per gateway. Under high load, cascading retries could cause silent payment failures if all gateways are slow simultaneously.
- **Client-side state sync**: The session persistence feature relies on local storage. If a user switches devices mid-checkout, the cart state may not carry over, leading to a confusing experience.
- **Increased API surface area**: The new checkout flow makes 3 additional API calls per transaction compared to the legacy flow, which could amplify latency issues if backend services degrade.
