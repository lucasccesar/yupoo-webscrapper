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

-- Varredura completa de needs_review = true (902 álbuns): apelidos/formas
-- curtas para times que já existiam (CSV ou lotes manuais anteriores) mas
-- não tinham essa grafia registrada.
INSERT INTO team_aliases (team_id, alias)
SELECT teams.id, extra.alias FROM teams
JOIN (VALUES
    ('Brasil', 'brazilian'),
    ('Argentina', 'argentine'),
    ('Argentina', 'argentinian'),
    ('Franca', 'french'),
    ('Alemanha', 'german'),
    ('Espanha', 'spanish'),
    ('Italia', 'italian'),
    ('Holanda', 'dutch'),
    ('Uruguai', 'uruguayan'),
    ('Mexico', 'mexican'),
    ('Estados Unidos', 'american'),
    ('Japao', 'japanese'),
    ('Coreia do Sul', 'korean'),
    ('Marrocos', 'moroccan'),
    ('Atlético Mineiro', 'mineiro athletic'),
    ('Flamengo', 'flamenco'),
    ('Fluminense', 'fluminese'),
    ('Palmeiras', 'papalmelas'),
    ('Vasco da Gama', 'da gama'),
    ('Vasco da Gama', 'vest da gama'),
    ('Atlético de Madrid', 'atletico madrid'),
    ('FC Barcelona', 'barca'),
    ('RC Deportivo', 'deportivo'),
    ('Rayo Vallecano', 'vallecano'),
    ('Real Betis', 'betis'),
    ('Real Sociedad', 'sociedad'),
    ('Albacete BP', 'albacete'),
    ('Ipswich Town FC', 'ipswich'),
    ('Leeds United FC', 'leeds'),
    ('Manchester City FC', 'man city'),
    ('Tottenham Hotspur FC', 'tottenham'),
    ('Cardiff City FC', 'cardiff'),
    ('ACF Fiorentina', 'florence'),
    ('FC Internazionale Milano', 'inter'),
    ('AC Milan', 'ac'),
    ('SSC Napoli', 'naples'),
    ('Venezia FC', 'venezia'),
    ('Venezia FC', 'venice'),
    ('FC Bayern München', 'bayern'),
    ('Bayer 04 Leverkusen', 'leverkusen'),
    ('Borussia Mönchengladbach', 'gladbach'),
    ('Palestino', 'cd palestina'),
    ('Universidad Católica', 'catholic'),
    ('Universidad Católica', 'catholic university'),
    ('Club Atlético Boca Juniors', 'boca'),
    ('Club Atlético Boca Juniors', 'boca junior'),
    ('Club Atlético Boca Juniors', 'boca juniors'),
    ('Club Atlético Newell''s Old Boys', 'newell old boys'),
    ('Club Atlético Newell''s Old Boys', 'newell''s old boys'),
    ('Club Atlético Newell''s Old Boys', 'newells old boys'),
    ('Club Atlético River Plate', 'river'),
    ('Club Atlético River Plate', 'river plate'),
    ('Atlanta United FC', 'atlanta'),
    ('LA Galaxy', 'galaxy'),
    ('New York Red Bulls', 'new york rb'),
    ('Sporting CP', 'sporting lisbon'),
    ('Club Olimpia', 'olimpia'),
    ('Club Olimpia', 'olympia'),
    ('Club América', 'americas'),
    ('Club América', 'club america'),
    ('Club Universidad Nacional', 'pumas'),
    ('Celtic FC', 'celtics'),
    ('Celtic FC', 'celtic'),
    ('Rangers FC', 'ranger'),
    ('Rangers FC', 'rangers'),
    ('Tigres UANL', 'tigers'),
    ('Vitória', 'victoria'),
    ('Sporting CP', 'lisbon'),
    ('Atlético de Madrid', 'atletico'),
    ('Los Angeles Football Club', 'los angeles'),
    ('AS Roma', 'rome'),
    ('Sevilla FC', 'seville'),
    ('Portugal', 'portuguese'),
    ('Atlético Mineiro', 'mineiro'),
    ('Torino FC', 'turin')
) AS extra(team_name, alias) ON teams.canonical_name = extra.team_name
ON CONFLICT (alias) DO NOTHING;
