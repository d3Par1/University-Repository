-- Database of experiment series of the UAV swarm model (story UAVS-30), PostgreSQL 17.
-- Part 1: tables. Master-detail chain: experiment -> run -> uav -> uav_event.

CREATE TABLE experiment (
    experiment_id integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name          varchar(100) NOT NULL UNIQUE,
    strategy      varchar(10)  NOT NULL CHECK (strategy IN ('auction', 'greedy')),
    uav_count     smallint     NOT NULL CHECK (uav_count BETWEEN 1 AND 50),
    max_steps     integer      NOT NULL DEFAULT 1000 CHECK (max_steps > 0),
    created_at    timestamptz  NOT NULL DEFAULT now()
);

CREATE TABLE run (
    run_id        integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    experiment_id integer      NOT NULL REFERENCES experiment ON DELETE RESTRICT,
    seed          integer      NOT NULL CHECK (seed >= 0),
    status        varchar(10)  NOT NULL DEFAULT 'running'
                               CHECK (status IN ('running', 'finished', 'failed')),
    steps         integer      NOT NULL DEFAULT 0 CHECK (steps >= 0),
    targets_total smallint     NOT NULL CHECK (targets_total > 0),
    targets_found smallint     NOT NULL DEFAULT 0 CHECK (targets_found >= 0),
    started_at    timestamptz  NOT NULL DEFAULT now(),
    finished_at   timestamptz,
    CONSTRAINT run_seed_unique     UNIQUE (experiment_id, seed),
    CONSTRAINT run_found_le_total  CHECK (targets_found <= targets_total),
    CONSTRAINT run_finished_at_set CHECK ((status = 'running') = (finished_at IS NULL))
);

CREATE TABLE uav (
    uav_id        integer      GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id        integer      NOT NULL REFERENCES run ON DELETE CASCADE,
    agent_no      smallint     NOT NULL CHECK (agent_no >= 1),
    battery_level numeric(5,2) NOT NULL DEFAULT 100 CHECK (battery_level BETWEEN 0 AND 100),
    recharges     smallint     NOT NULL DEFAULT 0 CHECK (recharges >= 0),
    depleted      boolean      NOT NULL DEFAULT false,
    CONSTRAINT uav_agent_unique UNIQUE (run_id, agent_no)
);

CREATE TABLE uav_event (
    event_id      bigint       GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    uav_id        integer      NOT NULL REFERENCES uav ON DELETE CASCADE,
    step          integer      NOT NULL CHECK (step >= 1),
    event_type    varchar(20)  NOT NULL CHECK (event_type IN ('low_battery', 'arrived_at_base',
                               'charged', 'target_reached', 'battery_depleted')),
    battery_level numeric(5,2) CHECK (battery_level BETWEEN 0 AND 100),
    CONSTRAINT uav_event_low_battery_level
        CHECK (event_type <> 'low_battery' OR battery_level IS NOT NULL)
);

CREATE INDEX uav_event_uav_step_idx ON uav_event (uav_id, step);
