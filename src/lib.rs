//! Library behind `orchnes`: load Agent Skills, validate them, route tasks
//! across model tiers, call supported models through one gateway, and export
//! skills to other agents' instruction formats.
//! `contract` and `runlog` are the data formats later runtime work builds on.
//!
//! # Example: a local routing decision
//!
//! Calculating the tier does not contact a provider or require an API key.
//! The sensitivity flag records a routing constraint; it is not a guarantee
//! about the privacy of a separately configured provider.
//!
//! ```
//! use orchnes::routing::{route, Factors, Tier};
//!
//! let result = route(
//!     Factors { complexity: 2, risk: 2, context: 2, capability: 1 },
//!     true,
//! ).unwrap();
//! assert_eq!(result.tier, Tier::T2);
//! assert!(result.local_only);
//! ```
//!

pub mod contract;
pub mod export;
pub mod gateway;
pub mod install;
pub mod routing;
pub mod runlog;
pub mod skill;
pub mod validate;
