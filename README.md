# AegisCloud
Autonomous Cloud Infrastructure Management Platform

A ₹0 local lab for learning how to run and recover containerized applications. The first MVP will show one real workload, its availability and the outcome of a recovery drill on a Mac. See [current progress and phase gates](PROJECT_STATUS.md) before trying to run it.

- [Inspect your Mac and check readiness](SETUP.md)
- [Architecture, resource budget and AWS mapping](ARCHITECTURE.md)

No hosted infrastructure, credit card or cloud account is required. GitHub Actions will be optional and local checks will remain the default.

The [local API](API.md) now reads live cluster inventory and saves PostgreSQL snapshots. See [verification instructions](TESTING.md).
