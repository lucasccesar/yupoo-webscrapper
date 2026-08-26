-- Apelidos curtos que vendedores usam mas não vieram no CSV (que só traz
-- um apelido "formal" por time). Adicionados manualmente conforme
-- aparecem em título real não reconhecido (needs_review).
INSERT INTO team_aliases (team_id, alias)
SELECT teams.id, extra.alias FROM teams
JOIN (VALUES
    ('Manchester United FC', 'm-u'),
    ('Inter Miami CF', 'miami'),
    ('Liverpool FC', 'lfc'),
    ('Coventry City FC', 'coventry'),
    ('Newcastle United FC', 'newcastle'),
    ('Borussia Dortmund', 'dortmund')
) AS extra(team_name, alias) ON teams.canonical_name = extra.team_name
ON CONFLICT (alias) DO NOTHING;
