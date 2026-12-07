# Architecture — SDLC Sample Project

> Synthetic fixture document; no production architecture decision is implied.

## Overview

The sample is a small, local task-list application with a presentation layer, a task service,
and in-memory sample data. It has no network, identity, persistence, or external-service
dependencies.

## Components

- **Task list:** displays sample tasks and their statuses.
- **Task service:** changes a selected task to complete.
- **Sample data:** provides a fixed set of tasks for walkthroughs.

## Quality and safety boundaries

The fixture is for workflow demonstrations only. It contains no real user data and makes no
external writes.
