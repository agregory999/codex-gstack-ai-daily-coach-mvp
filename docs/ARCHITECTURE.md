# Architecture

## Components

1. lesson-generator
2. admin-api
3. extension

## Core Flow

1. Generator creates immutable draft lesson artifact.
2. Admin API validates schema + lifecycle transition.
3. Admin API publishes by updating manifest pointer.
4. Extension fetches current manifest lesson and renders title, abstract, distilled insights, links, and steps.
5. Extension supports random prior lesson loading by listing `published/history/` via PAR and fetching selected lesson payload.
6. On fetch failure, extension falls back to cached lesson and shows stale banner.

## Lifecycle

- draft
- validated
- published
- archived
