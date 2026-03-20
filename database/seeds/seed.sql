INSERT INTO categories(name, description) VALUES
('conflict', 'Handling interpersonal conflict and tension'),
('leadership', 'Leading teams and motivating others'),
('communication', 'Clear and empathetic communication'),
('ethics', 'Ethical decision making under pressure')
ON CONFLICT (name) DO NOTHING;
