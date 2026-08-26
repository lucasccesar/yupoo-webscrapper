INSERT INTO teams (canonical_name) VALUES
    ('Brasil'), ('Argentina'), ('Franca'), ('Alemanha'), ('Espanha'),
    ('Inglaterra'), ('Portugal'), ('Italia'), ('Holanda'), ('Belgica'),
    ('Croacia'), ('Uruguai'), ('Mexico'), ('Estados Unidos'), ('Japao'),
    ('Coreia do Sul'), ('Marrocos'), ('Senegal'), ('Colombia'), ('Chile')
ON CONFLICT (canonical_name) DO NOTHING;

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
