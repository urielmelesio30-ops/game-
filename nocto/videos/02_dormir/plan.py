# Shot plan for video 2: ¿Qué le pasa a tu cuerpo si dejas de dormir?
NAVY, ORANGE, WHITE = (34, 37, 78), (240, 128, 50), (255, 255, 255)

PLAN = [
    # 1. gancho
    dict(bg='s', shots=[
        dict(r=('pose', 'bostezando'), rd='all', beats=[('Dos', dict(r=('expr', 'curioso'), rd='all'))]),
        dict(img='randy', card='1964: Randy Gardner, 17 años', beats=[
            ('extraño', dict(img='randy', zoom=1.35, focus=(0.25, 0.5))),
            ('mente', dict(img='randy', zoom=1.4, focus=(0.75, 0.3))),
        ]),
        dict(gesto='abrir', beats=[('hora', dict(diag='contador', modo='0-0'))]),
    ]),
    # 2. presentación
    dict(bg='s', walkin=2.0, shots=[
        dict(r=('pose', 'explicando'), rd=4.2, card='!Nocto Explica', cd=2.1),
        dict(r=('expr', 'riendo'), rd=2.6, beats=[
            ('hasta', dict(img='buho_real', card='¡Hasta los búhos dormimos!')),
            ('casi', dict(img='buho_real', zoom=1.3, focus=(0.45, 0.35))),
        ]),
        dict(r=('expr', 'pensativo'), rd='all', beats=[
            ('indefenso', dict(r=('pose', 'dormido'), rd='all')),
            ('naturaleza', dict(pizarra='Dormir tiene que ser\nmuy importante', psize=64)),
        ]),
    ]),
    # 3. ¿para qué dormimos?
    dict(bg='e', shots=[
        dict(r=('pose', 'pensando'), rd='all'),
        dict(r=('expr', 'curioso'), rd='all', beats=[('trabajar', dict(diag='cerebro', modo='archivos')), ('archivos', dict(diag='cerebro', modo='archivos', card='Como acomodar archivos en carpetas'))]),
        dict(img='laboratorio', card='Experimentos con ratones', beats=[
            ('limpia', dict(diag='cerebro', modo='limpieza')),
        ]),
        dict(diag='cerebro', modo='limpieza', beats=[
            ('qué', dict(r=('expr', 'misterioso'), rd='all')),
        ]),
    ]),
    # 4. etapas del sueño
    dict(bg='o', shots=[
        dict(gesto='abrir', beats=[('ciclos', dict(diag='ciclo'))]),
        dict(diag='ciclo', card='Sueño ligero: te despiertas fácil', beats=[
            ('respiración', dict(r=('pose', 'dormido'), rd='all')),
            ('músculos', dict(diag='ciclo')),
            ('profundo', dict(diag='ciclo', card='Sueño profundo: el cuerpo se repara')),
            ('niños', dict(r=('pose', 'pijama'), rd='all')),
        ]),
        dict(diag='ciclo', beats=[
            ('ojos', dict(r=('expr', 'sorprendido'), rd='all')),
            ('sueños', dict(diag='ciclo', card='Sueño REM: los sueños más locos')),
            ('paralizado', dict(r=('pose', 'dormido'), rd='all')),
        ]),
        dict(pizarra='4 o 5 ciclos\ncada noche', psize=76, beats=[('veamos', dict(gesto='abrir'))]),
    ]),
    # 5. primeras 24 horas
    dict(bg='e', shots=[
        dict(diag='contador', modo='0-0', card='7:00 de la mañana', beats=[('decides', dict(r=('expr', 'misterioso'), rd='all'))]),
        dict(gesto='abrir', beats=[
            ('diecisiete', dict(diag='contador', modo='0-17')),
            ('reflejos', dict(r=('pose', 'cansado'), rd='all')),
        ]),
        dict(img='manejando', card='Un estudio: desvelados vs. alcohol', beats=[
            ('resultado', dict(diag='alcohol')),
            ('veinticuatro', dict(diag='contador', modo='17-24', card='24 horas = como estar borracho')),
        ]),
        dict(img='manejando', zoom=1.3, focus=(0.25, 0.4), beats=[
            ('Tu', dict(r=('pose', 'mareado'), rd='all')),
        ]),
    ]),
    # 6. día 2
    dict(bg='s', shots=[
        dict(diag='contador', modo='24-36', beats=[('Treinta', dict(r=('pose', 'cansado'), rd='all'))]),
        dict(r=('pose', 'bostezando'), rd=2.4, card='Microsueños: apagones de segundos', beats=[
            ('abiertos', dict(r=('pose', 'dormido'), rd='all', shake=True)),
            ('nunca', dict(r=('expr', 'sorprendido'), rd='all')),
        ]),
        dict(r=('expr', 'pensativo'), rd=2.2, beats=[
            ('hambre', dict(img='refrigerador', card='Más hambre... de comida chatarra')),
        ]),
        dict(img='gripa', beats=[
            ('estudio', dict(diag='gripa')),
        ]),
    ]),
    # 7. día 3
    dict(bg='s', shots=[
        dict(diag='contador', modo='36-72', beats=[('despierto', dict(r=('pose', 'mareado'), rd='all'))]),
        dict(r=('expr', 'confundido'), rd='all', beats=[
            ('enojas', dict(r=('expr', 'asustado'), rd=1.8)),
            ('hablar', dict(r=('expr', 'confundido'), rd='all')),
        ]),
        dict(dark=0.5, r=('pose', 'asustado_alas'), rd=2.2, shake=True, beats=[
            ('sombras', dict(img='perchero', zoom=1.05)),
            ('perchero', dict(img='perchero', zoom=1.5, focus=(0.22, 0.35), shake=True)),
        ]),
        dict(r=('pose', 'mareado'), rd='all'),
    ]),
    # 8. animales
    dict(bg='o', shots=[
        dict(r=('expr', 'curioso'), rd=2.4, card='Dato curioso: animales que duermen raro'),
        dict(img='delfin', card='Delfines: duermen con medio cerebro', beats=[
            ('mitad', dict(img='delfin', zoom=1.3, focus=(0.5, 0.45))),
            ('aves', dict(r=('expr', 'sorprendido'), rd='all')),
        ]),
        dict(img='murcielagos', card='Murciélagos: ~20 horas al día', beats=[
            ('jirafas', dict(img='jirafa', card='Jirafas: apenas unas horas')),
        ]),
        dict(r=('pose', 'explicando'), rd='all'),
    ]),
    # 9. ¿qué pasó con Randy?
    dict(bg='e', shots=[
        dict(img='randy', zoom=1.1),
        dict(diag='contador', modo='0-264', card='¡11 días!', beats=[
            ('científico', dict(img='randy', focus=(0.75, 0.3), zoom=1.4)),
        ]),
        dict(img='randy', zoom=1.25, focus=(0.2, 0.6), beats=[
            ('cosas', dict(r=('pose', 'mareado'), rd='all')),
            ('creyó', dict(r=('expr', 'riendo'), rd='all', card='¡Creyó que era un jugador de fútbol americano!')),
        ]),
        dict(r=('pose', 'dormido'), rd='all', card='Durmió ~14 horas seguidas'),
        dict(pizarra='Guinness ya no acepta\neste récord', psize=60, beats=[
            ('Nadie', dict(r=('expr', 'misterioso'), rd='all')),
        ]),
    ]),
    # 10. ¿cuánto dormir?
    dict(bg='s', shots=[
        dict(r=('pose', 'pijama'), rd='all'),
        dict(diag='dormir'),
        dict(img='celular', card='1. Deja el celular antes de dormir', beats=[
            ('Dos', dict(pizarra='2. Mismo horario\ntodos los días', psize=62)),
            ('cuidado', dict(r=('pose', 'nervioso_cafe'), rd='all', card='3. Cuidado con el café en la tarde')),
        ]),
        dict(r=('expr', 'pensativo'), rd=2.4, card='Mito: "recupero el sueño el fin de semana"', beats=[
            ('Ayuda', dict(pizarra='Ayuda un poco...\npero no lo borra', psize=64)),
        ]),
    ]),
    # 11. cierre
    dict(bg='e', shots=[
        dict(diag='cerebro', modo='limpieza', beats=[('mientras', dict(r=('pose', 'pijama'), rd='all'))]),
        dict(r=('pose', 'senalando'), rd=2.6, card='¿Cuántas horas has aguantado sin dormir? ¡Dímelo en los comentarios!'),
        dict(gesto='abrir', card='Próximo video: el barco sin nadie a bordo', accent=True),
        dict(r=('pose', 'pijama'), rd='all', beats=[('dormir', dict(r=('pose', 'dormido'), rd='all'))]),
    ]),
]

TITLE = dict(dur=3.0, expr='sorprendido', lines=[
    ('¿QUÉ LE PASA', WHITE, 120),
    ('A TU CUERPO', WHITE, 120),
    ('SI NO DUERMES?', ORANGE, 150),
])

END = dict(dur=8.0, pose='dormido', lines=[
    ('¡Gracias por ver!', WHITE, 110, 120),
    ('Nos vemos en la próxima noche', ORANGE, 64, 260),
])
