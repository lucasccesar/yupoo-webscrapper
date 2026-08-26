-- Times que apareceram em títulos reais mas não vieram no CSV original
-- (docs/jerseys.csv), adicionados manualmente conforme apareceram como
-- needs_review.
INSERT INTO teams (canonical_name, division) VALUES
    ('Leicester City', 'EFL League One'),
    ('Crvena zvezda', 'Serbian SuperLiga'),
    ('Legia Warsaw', 'Ekstraklasa')
ON CONFLICT (canonical_name) DO UPDATE SET division = EXCLUDED.division;

INSERT INTO team_aliases (team_id, alias)
SELECT teams.id, extra.alias FROM teams
JOIN (VALUES
    ('Leicester City', 'leicester city'),
    ('Crvena zvezda', 'crvena zvezda'),
    ('Legia Warsaw', 'legia warsaw')
) AS extra(team_name, alias) ON teams.canonical_name = extra.team_name
ON CONFLICT (alias) DO NOTHING;
