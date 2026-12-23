PRAGMA foreign_keys=ON;
CREATE TABLE intake(id TEXT, revision INTEGER CHECK(revision IN (0,1)), service TEXT NOT NULL,
  PRIMARY KEY(id, revision));
CREATE TABLE finding(id TEXT, revision INTEGER, rule TEXT,
  PRIMARY KEY(id, revision, rule), FOREIGN KEY(id,revision) REFERENCES intake);
-- Aggregate before joining so multiple findings never multiply requests.
CREATE VIEW snapshot AS
SELECT i.*, COALESCE((SELECT group_concat(rule,' ') FROM
 (SELECT rule FROM finding f WHERE f.id=i.id AND f.revision=i.revision ORDER BY rule)), '') flags
FROM intake i;
CREATE VIEW comparison AS
SELECT a.id, a.service, a.flags initial, b.flags replay,
 CASE WHEN a.flags='' AND b.flags<>'' THEN 'Regression'
      WHEN b.flags<>'' THEN 'Open'
      WHEN a.flags<>'' THEN 'Cleared' ELSE 'Stable' END result
FROM snapshot a JOIN snapshot b ON a.id=b.id AND a.service=b.service
WHERE a.revision=0 AND b.revision=1;
