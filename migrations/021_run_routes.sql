-- Klift schema v21: the route of a run and of a planned run (ADR 0078). {"by", "source", "points": [[latitude, longitude], ...]}. NULL = none.
ALTER TABLE runs ADD COLUMN route jsonb CHECK (octet_length(route::text) <= 20000);
ALTER TABLE planned_workouts ADD COLUMN route jsonb CHECK (octet_length(route::text) <= 20000);
ALTER TABLE planned_workouts ADD CONSTRAINT planned_workouts_route_of_a_run CHECK (route IS NULL OR kind = 'run');
