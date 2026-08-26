INSERT INTO teams (canonical_name, division) VALUES
    ('Brasil', 'Seleção'), ('Argentina', 'Seleção'), ('Franca', 'Seleção'), ('Alemanha', 'Seleção'), ('Espanha', 'Seleção'),
    ('Inglaterra', 'Seleção'), ('Portugal', 'Seleção'), ('Italia', 'Seleção'), ('Holanda', 'Seleção'), ('Belgica', 'Seleção'),
    ('Croacia', 'Seleção'), ('Uruguai', 'Seleção'), ('Mexico', 'Seleção'), ('Estados Unidos', 'Seleção'), ('Japao', 'Seleção'),
    ('Coreia do Sul', 'Seleção'), ('Marrocos', 'Seleção'), ('Senegal', 'Seleção'), ('Colombia', 'Seleção'), ('Chile', 'Seleção')
ON CONFLICT (canonical_name) DO UPDATE SET division = EXCLUDED.division;

INSERT INTO team_aliases (team_id, alias)
SELECT teams.id, aliases.alias FROM teams
JOIN (VALUES
    ('Brasil', 'brazil'), ('Brasil', 'brasil'),
    ('Argentina', 'argentina'),
    ('Franca', 'france'), ('Franca', 'franca'),
    ('Alemanha', 'germany'), ('Alemanha', 'alemanha'),
    ('Espanha', 'spain'), ('Espanha', 'espanha'),
    ('Inglaterra', 'england'), ('Inglaterra', 'inglaterra'),
    ('Portugal', 'portugal'),
    ('Italia', 'italy'), ('Italia', 'italia'),
    ('Holanda', 'netherlands'), ('Holanda', 'holland'),
    ('Belgica', 'belgium'), ('Belgica', 'belgica'),
    ('Croacia', 'croatia'), ('Croacia', 'croacia'),
    ('Uruguai', 'uruguay'), ('Uruguai', 'uruguai'),
    ('Mexico', 'mexico'),
    ('Estados Unidos', 'usa'), ('Estados Unidos', 'united states'),
    ('Japao', 'japan'), ('Japao', 'japao'),
    ('Coreia do Sul', 'korea'), ('Coreia do Sul', 'south korea'),
    ('Marrocos', 'morocco'), ('Marrocos', 'marrocos'),
    ('Senegal', 'senegal'),
    ('Colombia', 'colombia'),
    ('Chile', 'chile')
) AS aliases(team_name, alias) ON teams.canonical_name = aliases.team_name
ON CONFLICT (alias) DO NOTHING;
