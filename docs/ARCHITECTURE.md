# System Architecture

## Components
- Flutter mobile/web client
- FastAPI backend with modular services
- PostgreSQL + pgvector for transactional and retrieval data
- Redis for queueing and async jobs
- Scenario generation and RAG ingestion pipelines

## AI Pipeline
1. Onboarding captures profile and goals.
2. Personalization service selects difficulty and focus traits.
3. Daily challenge service delivers 10 scenarios.
4. Response evaluation combines rubric + LLM-ready evaluator.
5. Scoring service updates six behavioral traits over time.
6. Dashboard exposes trends, streaks, and achievements.
7. Moderation and bias hooks capture risky content/events.

## Reinforcement Learning Path
- Contextual bandit policy over scenario category+difficulty.
- Reward from completion, feedback helpfulness, and trait gains.
- Offline replay before production rollout.

## Scalability
- Start as modular monolith.
- Split into user/scenario/scoring/analytics services at growth.
- Add partitioning, read replicas, and async workers.
