# Database Design — Community Skill Bank

**RDBMS:** PostgreSQL (`psycopg2-binary`) in live environments; SQLite in isolated `pytest` / benchmark environments.  
**ORM / Migration Engine:** SQLAlchemy `2.0.51` + Alembic `1.18.5` (`13` revisions, head `f5a6b7c8d9e0`).  
**Total Registered Application Tables:** `19` (+ `alembic_version`).

---

## 1. Complete Schema Inventory (19 Tables)

| # | Table Name | Model Module | Primary Key & Key Foreign Keys / Constraints |
|---|---|---|---|
| 1 | `users` | `user.py` | `id`; unique indexed `email`; `role`, `availability`, `is_active`, `latitude`, `longitude` |
| 2 | `volunteer_profiles` | `volunteer_profile.py` | `id`; unique FK `user_id -> users.id` (`CASCADE`), `max_travel_distance_km` |
| 3 | `skills` | `models.py` | `id`; FK `owner_id -> users.id`; canonical `category`, normalized `proficiency`, `experience_years` |
| 4 | `emergencies` | `models.py` | `id`; FK `reporter_id -> users.id`; `severity`, `status`, coordinates |
| 5 | `emergency_requirements` | `emergency_requirement.py` | `id`; FK `emergency_id -> emergencies.id` (`CASCADE`); `skill_category`, `min_proficiency`, `urgency`, `min_volunteers_needed`, `requires_verification` |
| 6 | `emergency_assignments` | `emergency_assignment.py` | `id`; unique `(emergency_id, volunteer_id)`; FKs `emergency_id`, `requirement_id`, `volunteer_id`, `assigned_by_id` |
| 7 | `volunteer_certifications` | `volunteer_certification.py` | `id`; FKs `user_id -> users.id`, `skill_id -> skills.id`, `verified_by_id -> users.id`; `verification_status`, `expiry_date` |
| 8 | `volunteer_trainings` | `volunteer_training.py` | `id`; FKs `user_id -> users.id`, `verified_by_id -> users.id`; `hours_completed`, `status` |
| 9 | `assignment_feedbacks` | `assignment_feedback.py` | `id`; unique `(assignment_id, submitted_by_id)`; FKs `emergency_id`, `assignment_id`, `volunteer_id`, `submitted_by_id` |
| 10 | `community_activities` | `community_activity.py` | `id`; FK `organizer_id -> users.id`; `activity_type`, `location_name`, `capacity`, `status` |
| 11 | `community_participations` | `community_participation.py` | `id`; unique `(activity_id, volunteer_id)`; FKs `activity_id`, `volunteer_id` |
| 12 | `notifications` | `notification.py` | `id`; FK `user_id -> users.id`; `type`, `severity`, `is_read`, composite index `(user_id, is_read)` |
| 13 | `knowledge_documents` | `knowledge_document.py` | `id`; FK `created_by_id -> users.id`; `category`, `disaster_type`, `status` |
| 14 | `simulation_scenarios` | `simulation.py` | `id`; FK `creator_id -> users.id`; `disaster_type`, `center_latitude`, `center_longitude`, `affected_radius_km`, `demand_multiplier` |
| 15 | `simulation_requirements` | `simulation.py` | `id`; FK `scenario_id -> simulation_scenarios.id` (`CASCADE`) |
| 16 | `simulation_results` | `simulation.py` | `id`; unique FK `scenario_id -> simulation_scenarios.id` (`CASCADE`); JSON `skill_breakdown_json`, `timeline_json` |
| 17 | `audit_logs` | `audit_log.py` | `id`; FK `actor_user_id -> users.id` (`SET NULL`); `action`, `entity_type`, `entity_id`, `ip_address`, `metadata_json`, composite indexes `(action, timestamp)`, `(entity_type, entity_id)` |
| 18 | `password_reset_tokens` | `password_reset_token.py` | `id`; FK `user_id -> users.id` (`CASCADE`); unique indexed SHA-256 `token_hash`, `expires_at`, `used_at` |
| 19 | `sync_action_logs` | `sync_action_log.py` | `id`; FK `user_id -> users.id` (`CASCADE`); unique `(user_id, client_action_id)` (`uq_sync_user_action`), `action_type`, `outcome`, `result_json` |

---

## 2. Database Initialization & Migration Lineage

All 19 application tables are registered in `backend/migrations/env.py` and `backend/app/database/init_db.py`:

1. **Greenfield (empty DB):** `python -m app.database.init_db` creates all 19 tables via SQLAlchemy metadata and stamps Alembic to `f5a6b7c8d9e0`.
2. **Existing DB upgrade:** `alembic upgrade head` applies additive migrations safely without dropping existing data:
   - `d0d2b217ce59` -> `b3c4d5e6f7a8` -> `c4d5e6f7a8b9` -> `e7f8a9b0c1d2` -> `e8f9a0b1c2d3` -> `d5e6f7a8b9c0` -> `f9a0b1c2d3e4` -> `a0b1c2d3e4f5` -> `b1c2d3e4f5a6` -> `c2d3e4f5a6b7` -> `d3e4f5a6b7c8` -> `e4f5a6b7c8d9` -> **`f5a6b7c8d9e0` (`security_taxonomy_sync_hardening`, HEAD)**
