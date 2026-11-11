-- Part 3: the minimal data the tests need - two experiment series, four runs, two journals.

INSERT INTO experiment (name, strategy, uav_count, max_steps) VALUES
    ('Пошук цілей: аукціон', 'auction', 3, 200),              -- experiment 1
    ('Пошук цілей: жадібний розподіл', 'greedy', 3, 200);     -- experiment 2

CALL start_run(1, 1, 5);    -- run 1: auction, seed 1, UAVs 1-3
CALL start_run(1, 2, 5);    -- run 2: auction, seed 2, UAVs 4-6
CALL start_run(2, 1, 5);    -- run 3: greedy,  seed 1, UAVs 7-9
CALL start_run(2, 2, 5);    -- run 4: greedy,  seed 2, UAVs 10-12, stays running

INSERT INTO uav_event (uav_id, step, event_type, battery_level) VALUES
    (1, 40, 'low_battery', 19.50),      -- UAV 1 returns, charges and continues
    (1, 46, 'arrived_at_base', NULL),
    (1, 54, 'charged', NULL),
    (2, 90, 'target_reached', NULL),
    (7, 60, 'low_battery', 19.00),      -- UAV 7 does not reach the base
    (7, 98, 'battery_depleted', NULL);

CALL finish_run(1, 120, 5);     -- 100 % of targets
CALL finish_run(2, 160, 4);     --  80 %
CALL finish_run(3, 180, 3);     --  60 %
