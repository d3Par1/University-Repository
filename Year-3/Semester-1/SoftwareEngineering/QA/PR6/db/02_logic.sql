-- Part 2: functions, triggers and stored procedures that hold the business rules.

-- Share of found targets of a run, in percent.
CREATE FUNCTION run_success_rate(p_run_id integer) RETURNS numeric
LANGUAGE plpgsql STABLE AS $$
DECLARE
    v_rate numeric;
BEGIN
    SELECT round(100.0 * targets_found / targets_total, 2) INTO v_rate
      FROM run WHERE run_id = p_run_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'run % not found', p_run_id;
    END IF;
    RETURN v_rate;
END $$;

-- Summary table "auction vs greedy" (UAVS-30): finished runs only.
CREATE FUNCTION strategy_summary()
RETURNS TABLE (strategy varchar, runs bigint, avg_steps numeric, avg_success numeric,
               depleted_uavs bigint)
LANGUAGE sql STABLE AS $$
    SELECT e.strategy,
           count(*),
           round(avg(r.steps), 1),
           round(avg(run_success_rate(r.run_id)), 2),
           sum((SELECT count(*) FROM uav u WHERE u.run_id = r.run_id AND u.depleted))::bigint
      FROM run r JOIN experiment e USING (experiment_id)
     WHERE r.status = 'finished'
     GROUP BY e.strategy
     ORDER BY e.strategy;
$$;

-- A finished or failed run is immutable; the finish time is set automatically.
CREATE FUNCTION run_status_guard() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF OLD.status <> 'running' THEN
        RAISE EXCEPTION 'run % is % and cannot be changed', OLD.run_id, OLD.status;
    END IF;
    IF NEW.status <> 'running' THEN
        NEW.finished_at := clock_timestamp();
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER run_status_guard BEFORE UPDATE ON run
    FOR EACH ROW EXECUTE FUNCTION run_status_guard();

-- A run cannot have more UAVs than its experiment defines.
CREATE FUNCTION uav_limit() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_limit smallint;
    v_count integer;
BEGIN
    SELECT e.uav_count INTO v_limit
      FROM run r JOIN experiment e USING (experiment_id)
     WHERE r.run_id = NEW.run_id;
    SELECT count(*) INTO v_count FROM uav WHERE run_id = NEW.run_id;
    IF v_count >= v_limit THEN
        RAISE EXCEPTION 'run % already has % UAVs, the limit of its experiment',
                        NEW.run_id, v_count;
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER uav_limit BEFORE INSERT ON uav
    FOR EACH ROW EXECUTE FUNCTION uav_limit();

-- Journal rules: only a running run accepts events, steps stay within the experiment limit
-- and never go back.
CREATE FUNCTION uav_event_guard() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_status    varchar;
    v_max_steps integer;
    v_last_step integer;
BEGIN
    SELECT r.status, e.max_steps INTO v_status, v_max_steps
      FROM uav u JOIN run r USING (run_id) JOIN experiment e USING (experiment_id)
     WHERE u.uav_id = NEW.uav_id;
    IF v_status <> 'running' THEN
        RAISE EXCEPTION 'run is %, its journal is closed', v_status;
    END IF;
    IF NEW.step > v_max_steps THEN
        RAISE EXCEPTION 'step % exceeds the limit % of the experiment', NEW.step, v_max_steps;
    END IF;
    SELECT max(step) INTO v_last_step FROM uav_event WHERE uav_id = NEW.uav_id;
    IF NEW.step < v_last_step THEN
        RAISE EXCEPTION 'step % is earlier than the last recorded step %', NEW.step, v_last_step;
    END IF;
    RETURN NEW;
END $$;

CREATE TRIGGER uav_event_guard BEFORE INSERT ON uav_event
    FOR EACH ROW EXECUTE FUNCTION uav_event_guard();

-- Every stored event updates the state of its UAV.
CREATE FUNCTION uav_event_apply() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    UPDATE uav
       SET battery_level = CASE NEW.event_type
                               WHEN 'low_battery'      THEN NEW.battery_level
                               WHEN 'charged'          THEN 100
                               WHEN 'battery_depleted' THEN 0
                               ELSE battery_level
                           END,
           recharges = recharges + (NEW.event_type = 'charged')::int,
           depleted  = depleted OR NEW.event_type = 'battery_depleted'
     WHERE uav_id = NEW.uav_id;
    RETURN NULL;
END $$;

CREATE TRIGGER uav_event_apply AFTER INSERT ON uav_event
    FOR EACH ROW EXECUTE FUNCTION uav_event_apply();

-- Starts a run of an experiment: creates the run and its UAVs with a full battery.
CREATE PROCEDURE start_run(p_experiment_id integer, p_seed integer, p_targets_total integer,
                           INOUT p_run_id integer DEFAULT NULL)
LANGUAGE plpgsql AS $$
DECLARE
    v_uav_count smallint;
BEGIN
    SELECT uav_count INTO v_uav_count FROM experiment WHERE experiment_id = p_experiment_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'experiment % not found', p_experiment_id;
    END IF;
    INSERT INTO run (experiment_id, seed, targets_total)
    VALUES (p_experiment_id, p_seed, p_targets_total)
    RETURNING run_id INTO p_run_id;
    INSERT INTO uav (run_id, agent_no)
    SELECT p_run_id, n FROM generate_series(1, v_uav_count) AS n;
END $$;

-- Finishes a run and stores its result.
CREATE PROCEDURE finish_run(p_run_id integer, p_steps integer, p_targets_found integer)
LANGUAGE plpgsql AS $$
DECLARE
    v_max_steps integer;
BEGIN
    SELECT e.max_steps INTO v_max_steps
      FROM run r JOIN experiment e USING (experiment_id)
     WHERE r.run_id = p_run_id;
    IF NOT FOUND THEN
        RAISE EXCEPTION 'run % not found', p_run_id;
    END IF;
    IF p_steps > v_max_steps THEN
        RAISE EXCEPTION 'steps % exceed the limit % of the experiment', p_steps, v_max_steps;
    END IF;
    UPDATE run
       SET status = 'finished', steps = p_steps, targets_found = p_targets_found
     WHERE run_id = p_run_id;
END $$;
